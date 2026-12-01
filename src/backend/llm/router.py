"""Provider router with failover, cooldowns, JSON repair retries, and usage observability."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.llm.base import (
    DEFAULT_TIMEOUT_SECONDS,
    LLMCallResult,
    Provider,
    ProviderInvalidResponseError,
    ProviderRateLimitError,
    ProviderTransientError,
    ProviderUnavailableError,
    RouterMeta,
)
from src.backend.llm.gemini import GeminiProvider
from src.backend.llm.groq import GroqProvider
from src.backend.llm.nvidia import NvidiaProvider
from src.backend.llm.ollama import OllamaProvider
from src.backend.llm.openrouter import OpenRouterProvider
from src.backend.llm.schemas import parse_and_validate_json
from src.backend.util.logging import get_logger, log_structured

SchemaT = TypeVar("SchemaT", bound=BaseModel)

PROVIDER_ORDER = ("gemini", "groq", "nvidia", "openrouter", "ollama")
MAX_JSON_REPAIR_RETRIES = 2
TRANSIENT_BACKOFF_SECONDS = 1.0
REPAIR_PROMPT_SUFFIX = (
    "\n\nReturn valid JSON only matching the required schema. "
    "Do not include markdown or explanatory text."
)

# Global provider cooldown map (provider -> monotonic expiry), guarded by _COOLDOWN_LOCK.
_COOLDOWN_LOCK = threading.Lock()
_COOLDOWN_MAP: dict[str, float] = {}


def clear_cooldowns() -> None:
    """Reset the shared provider cooldown map (primarily for test isolation)."""
    with _COOLDOWN_LOCK:
        _COOLDOWN_MAP.clear()


def build_providers(
    settings: Settings,
    *,
    clock_fn: Callable[[], float] = time.monotonic,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> list[Provider]:
    """Instantiate configured providers in the fixed failover order."""
    candidates: list[Provider] = [
        GeminiProvider(
            api_key=settings.gemini_api_key,
            model_extract=settings.model_extract_primary,
            model_cluster=settings.model_cluster_primary,
        ),
        GroqProvider(
            api_key=settings.groq_api_key,
            model=settings.model_extract_fallback_groq,
            transcribe_model=settings.model_transcribe_groq,
            tpm_limit=settings.groq_tpm_limit,
            clock_fn=clock_fn,
            sleep_fn=sleep_fn,
        ),
        NvidiaProvider(
            api_key=settings.nvidia_api_key,
            model=settings.model_nvidia,
            base_url=settings.nvidia_base_url,
            rpm_limit=settings.nvidia_rpm_limit,
            clock_fn=clock_fn,
            sleep_fn=sleep_fn,
        ),
        OpenRouterProvider(
            api_key=settings.openrouter_api_key,
            model=settings.model_fallback_openrouter,
        ),
        OllamaProvider(
            base_url=settings.ollama_base_url,
            model=settings.model_fallback_ollama,
        ),
    ]
    return [p for p in candidates if p.is_configured()]


class ProviderRouter:
    """Routes structured LLM JSON calls and Whisper transcriptions across free providers."""

    def __init__(
        self,
        settings: Settings,
        *,
        providers: Sequence[Provider] | None = None,
        conn: sqlite3.Connection | None = None,
        run_id: str | None = None,
        clock_fn: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
        cooldowns: dict[str, float] | None = None,
    ) -> None:
        self._settings = settings
        self._clock = clock_fn
        self._sleep = sleep_fn
        self._conn = conn
        self._run_id = run_id
        self._logger = get_logger("verisynth.llm")
        self._db_lock = threading.Lock()
        self._cooldowns = cooldowns if cooldowns is not None else _COOLDOWN_MAP
        self._cooldown_lock = threading.Lock() if cooldowns is not None else _COOLDOWN_LOCK
        self._providers = (
            [p for p in providers if p.is_configured()]
            if providers is not None
            else build_providers(settings, clock_fn=clock_fn, sleep_fn=sleep_fn)
        )

    @property
    def db_lock(self) -> threading.Lock:
        """Mutex protecting shared SQLite connection writes across concurrent callers."""
        return self._db_lock

    def _is_cooling(self, provider_name: str) -> bool:
        with self._cooldown_lock:
            until = self._cooldowns.get(provider_name)
            if until is None:
                return False
            if self._clock() >= until:
                del self._cooldowns[provider_name]
                return False
            return True

    def _set_cooldown(self, provider_name: str, retry_after: float) -> None:
        with self._cooldown_lock:
            self._cooldowns[provider_name] = self._clock() + max(1.0, retry_after)

    def _record_usage(
        self,
        *,
        stage: str,
        provider: str,
        model: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        ok: bool,
        latency_ms: int = 0,
        event_name: str,
        error_code: str | None = None,
    ) -> None:
        if self._conn is not None and self._run_id is not None:
            with self._db_lock:
                repositories.add_llm_usage(
                    self._conn,
                    run_id=self._run_id,
                    stage=stage,
                    provider=provider,
                    model=model,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    ok=ok,
                    latency_ms=latency_ms,
                )
        log_structured(
            self._logger,
            level="info" if ok else "warning",
            event=event_name,
            run_id=self._run_id,
            stage=stage,
            provider=provider,
            model=model,
            latency_ms=latency_ms,
            ok=ok,
            error_code=error_code,
        )

    def _record_event(self, *, stage: str, level: str, message: str, provider: str | None) -> None:
        if self._conn is not None and self._run_id is not None:
            with self._db_lock:
                repositories.add_run_event(
                    self._conn,
                    run_id=self._run_id,
                    stage=stage,
                    level=level,
                    message=message,
                    provider=provider,
                )

    def _call_with_transient_retry(
        self,
        provider: Provider,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float,
    ) -> LLMCallResult:
        try:
            return provider.complete(stage, system, user, timeout_s=timeout_s)
        except ProviderTransientError:
            self._sleep(TRANSIENT_BACKOFF_SECONDS)
            return provider.complete(stage, system, user, timeout_s=timeout_s)

    def complete_json(
        self,
        stage: str,
        system: str,
        user: str,
        schema: type[SchemaT],
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> tuple[SchemaT, RouterMeta]:
        """Execute a structured JSON call with failover, cooldowns, and <=2 repair retries."""
        switched_from: list[str] = []
        total_attempts = 0

        for provider in self._providers:
            if self._is_cooling(provider.name):
                switched_from.append(provider.name)
                continue

            model = provider.model_for_stage(stage)
            current_user = user

            for repair_attempt in range(MAX_JSON_REPAIR_RETRIES + 1):
                total_attempts += 1
                try:
                    result = self._call_with_transient_retry(
                        provider, stage, system, current_user, timeout_s=timeout_s
                    )
                except ProviderRateLimitError as exc:
                    self._set_cooldown(provider.name, exc.retry_after or 60.0)
                    self._record_usage(
                        stage=stage,
                        provider=provider.name,
                        model=model,
                        ok=False,
                        event_name="provider_rate_limited",
                        error_code=exc.code,
                    )
                    self._record_event(
                        stage=stage,
                        level="warning",
                        message=f"{provider.name} rate-limited (429); switching to fallback.",
                        provider=provider.name,
                    )
                    switched_from.append(provider.name)
                    break
                except (ProviderTransientError, ProviderInvalidResponseError) as exc:
                    self._record_usage(
                        stage=stage,
                        provider=provider.name,
                        model=model,
                        ok=False,
                        event_name="provider_failed",
                        error_code=exc.code,
                    )
                    self._record_event(
                        stage=stage,
                        level="warning",
                        message=f"{provider.name} failed; switching to fallback.",
                        provider=provider.name,
                    )
                    switched_from.append(provider.name)
                    break

                try:
                    parsed = parse_and_validate_json(result.raw_text, schema)
                except (json.JSONDecodeError, ValidationError, ValueError):
                    self._record_usage(
                        stage=stage,
                        provider=result.provider,
                        model=result.model,
                        prompt_tokens=result.prompt_tokens,
                        completion_tokens=result.completion_tokens,
                        ok=False,
                        latency_ms=result.latency_ms,
                        event_name="invalid_json_retry",
                        error_code="VALIDATION_ERROR",
                    )
                    if repair_attempt < MAX_JSON_REPAIR_RETRIES:
                        current_user = user + REPAIR_PROMPT_SUFFIX
                        continue
                    self._record_event(
                        stage=stage,
                        level="warning",
                        message=(
                            f"{provider.name} returned invalid JSON after repair retries; "
                            "switching to fallback."
                        ),
                        provider=provider.name,
                    )
                    switched_from.append(provider.name)
                    break

                self._record_usage(
                    stage=stage,
                    provider=result.provider,
                    model=result.model,
                    prompt_tokens=result.prompt_tokens,
                    completion_tokens=result.completion_tokens,
                    ok=True,
                    latency_ms=result.latency_ms,
                    event_name="llm_call_ok",
                )
                if switched_from:
                    self._record_event(
                        stage=stage,
                        level="info",
                        message=f"Switched to backup model ({result.provider}).",
                        provider=result.provider,
                    )
                return parsed, RouterMeta(
                    provider=result.provider,
                    model=result.model,
                    prompt_tokens=result.prompt_tokens,
                    completion_tokens=result.completion_tokens,
                    latency_ms=result.latency_ms,
                    attempts=total_attempts,
                    switched_from=tuple(switched_from),
                )

        raise ProviderUnavailableError()

    def transcribe(self, audio_path: str | Path, *, timeout_s: float = 60.0) -> str:
        """Transcribe audio using configured Groq Whisper provider."""
        groq = next((p for p in self._providers if isinstance(p, GroqProvider)), None)
        if groq is None or self._is_cooling(groq.name):
            raise ProviderUnavailableError("Transcription provider unavailable.")

        started = self._clock()
        try:
            text = groq.transcribe(audio_path, timeout_s=timeout_s)
        except ProviderRateLimitError as exc:
            self._set_cooldown(groq.name, exc.retry_after or 60.0)
            self._record_usage(
                stage="transcribe",
                provider=groq.name,
                model=self._settings.model_transcribe_groq or "whisper",
                ok=False,
                event_name="transcribe_rate_limited",
                error_code=exc.code,
            )
            raise
        except (ProviderTransientError, ProviderInvalidResponseError) as exc:
            self._record_usage(
                stage="transcribe",
                provider=groq.name,
                model=self._settings.model_transcribe_groq or "whisper",
                ok=False,
                event_name="transcribe_failed",
                error_code=exc.code,
            )
            raise

        latency_ms = max(0, int((self._clock() - started) * 1000))
        self._record_usage(
            stage="transcribe",
            provider=groq.name,
            model=self._settings.model_transcribe_groq or "whisper",
            ok=True,
            latency_ms=latency_ms,
            event_name="transcribe_ok",
        )
        return text
