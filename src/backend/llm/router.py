"""Provider router with failover, cooldowns, JSON repair retries, and usage observability."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.llm.base import (
    DEFAULT_TIMEOUT_SECONDS,
    LLMCallResult,
    Provider,
    ProviderError,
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
from src.backend.util.logging import get_logger, log_structured, redact_secrets

SchemaT = TypeVar("SchemaT", bound=BaseModel)

PROVIDER_ORDER = ("gemini", "groq", "nvidia", "openrouter", "ollama")
MAX_JSON_REPAIR_RETRIES = 2
TRANSIENT_BACKOFF_SECONDS = 1.0
MAX_RATE_LIMIT_RECOVERY_WAIT_SECONDS = 15.0
MAX_RATE_LIMIT_RECOVERY_ATTEMPTS = 2
_DEAD_PROVIDER_COOLDOWN_CODES = frozenset({401, 402, 403, 404, 410})
_HTTP_FAILURE_HINTS: dict[int, str] = {
    400: "HTTP 400 (rejected request or MODEL_* ID)",
    401: "HTTP 401 (check API key)",
    402: "HTTP 402 (credits or quota exhausted)",
    403: "HTTP 403 (access denied)",
    404: "HTTP 404 (invalid or retired MODEL_* ID)",
    410: "HTTP 410 (retired MODEL_* ID)",
    422: "HTTP 422 (rejected request or MODEL_* ID)",
}
REPAIR_PROMPT_SUFFIX = (
    "\n\nReturn valid JSON only matching the required schema. "
    "Do not include markdown or explanatory text."
)


def _format_provider_error(exc: ProviderError) -> str:
    """Return a concise, secret-free failure reason safe for logs and run_events."""
    if exc.status_code in _HTTP_FAILURE_HINTS:
        return _HTTP_FAILURE_HINTS[exc.status_code]
    if exc.status_code is not None:
        return f"HTTP {exc.status_code}"
    return redact_secrets(exc.message)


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
        self._recovery_lock = threading.Lock()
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

    def _remaining_cooldown(self, provider_name: str) -> float:
        with self._cooldown_lock:
            until = self._cooldowns.get(provider_name)
            if until is None:
                return 0.0
            remaining = until - self._clock()
            if remaining <= 0.0:
                del self._cooldowns[provider_name]
                return 0.0
            return remaining

    def _cooldown_until(self, provider_name: str) -> float | None:
        with self._cooldown_lock:
            return self._cooldowns.get(provider_name)

    def _clear_provider_cooldown(
        self, provider_name: str, expected_until: float | None = None
    ) -> bool:
        with self._cooldown_lock:
            current = self._cooldowns.get(provider_name)
            if expected_until is not None and current is not None and current != expected_until:
                return False
            self._cooldowns.pop(provider_name, None)
            return True

    def _is_cooling(self, provider_name: str) -> bool:
        return self._remaining_cooldown(provider_name) > 0.0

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
        detail: str | None = None,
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
            detail=detail,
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

    def _fallback_suffix(self, remaining_providers: Sequence[Provider]) -> tuple[bool, str]:
        has_next = any(not self._is_cooling(p.name) for p in remaining_providers)
        return has_next, "switching to fallback." if has_next else "no healthy fallback remaining."

    def _try_provider(
        self,
        *,
        provider: Provider,
        remaining_providers: Sequence[Provider],
        stage: str,
        system: str,
        user: str,
        schema: type[SchemaT],
        timeout_s: float,
        recovery_attempt: int,
        forced_provider: str | None,
        switched_from: list[str],
    ) -> tuple[tuple[SchemaT, RouterMeta] | None, int, float | None, str | None]:
        """Attempt one provider (with <=2 JSON repair retries); returns result or failure info."""
        model = provider.model_for_stage(stage)
        current_user = user
        attempts = 0

        for repair_attempt in range(MAX_JSON_REPAIR_RETRIES + 1):
            attempts += 1
            try:
                result = self._call_with_transient_retry(
                    provider, stage, system, current_user, timeout_s=timeout_s
                )
            except ProviderRateLimitError as exc:
                wait_s = max(1.0, exc.retry_after if exc.retry_after is not None else 8.0)
                self._set_cooldown(provider.name, wait_s)
                detail = f"HTTP 429 rate-limited ({int(round(wait_s))}s wait)"
                self._record_usage(
                    stage=stage,
                    provider=provider.name,
                    model=model,
                    ok=False,
                    event_name="provider_rate_limited",
                    error_code=exc.code,
                    detail=detail,
                )
                has_next, suffix = self._fallback_suffix(remaining_providers)
                if (
                    has_next
                    or wait_s > MAX_RATE_LIMIT_RECOVERY_WAIT_SECONDS
                    or recovery_attempt >= MAX_RATE_LIMIT_RECOVERY_ATTEMPTS
                ):
                    self._record_event(
                        stage=stage,
                        level="warning",
                        message=f"{provider.name} rate-limited (429); {suffix}",
                        provider=provider.name,
                    )
                short_wait = wait_s if wait_s <= MAX_RATE_LIMIT_RECOVERY_WAIT_SECONDS else None
                switched_from.append(provider.name)
                return None, attempts, short_wait, f"{provider.name}: {detail}"
            except (ProviderTransientError, ProviderInvalidResponseError) as exc:
                detail = _format_provider_error(exc)
                if (
                    isinstance(exc, ProviderInvalidResponseError)
                    and exc.status_code in _DEAD_PROVIDER_COOLDOWN_CODES
                ):
                    self._set_cooldown(provider.name, 60.0)
                _has_next, suffix = self._fallback_suffix(remaining_providers)
                self._record_usage(
                    stage=stage,
                    provider=provider.name,
                    model=model,
                    ok=False,
                    event_name="provider_failed",
                    error_code=exc.code,
                    detail=detail,
                )
                self._record_event(
                    stage=stage,
                    level="warning",
                    message=f"{provider.name} failed ({detail}); {suffix}",
                    provider=provider.name,
                )
                switched_from.append(provider.name)
                return None, attempts, None, f"{provider.name}: {detail}"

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
                _has_next, suffix = self._fallback_suffix(remaining_providers)
                self._record_event(
                    stage=stage,
                    level="warning",
                    message=(
                        f"{provider.name} returned invalid JSON after repair retries; {suffix}"
                    ),
                    provider=provider.name,
                )
                switched_from.append(provider.name)
                return None, attempts, None, f"{provider.name}: returned invalid JSON after retries"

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
            distinct_switched = tuple(
                dict.fromkeys(p for p in switched_from if p != result.provider)
            )
            if distinct_switched:
                self._record_event(
                    stage=stage,
                    level="info",
                    message=f"Switched to backup model ({result.provider}).",
                    provider=result.provider,
                )
            elif forced_provider == result.provider:
                self._record_event(
                    stage=stage,
                    level="info",
                    message=f"Recovered on retry ({result.provider}).",
                    provider=result.provider,
                )
            meta = RouterMeta(
                provider=result.provider,
                model=result.model,
                prompt_tokens=result.prompt_tokens,
                completion_tokens=result.completion_tokens,
                latency_ms=result.latency_ms,
                attempts=attempts,
                switched_from=distinct_switched,
            )
            return (parsed, meta), attempts, None, None

        return None, attempts, None, None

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
        if not self._providers:
            hints = self._settings.unpaired_provider_hints()
            detail = (
                "; ".join(hints)
                if hints
                else "set an API key + MODEL_* or OLLAMA_BASE_URL + MODEL_FALLBACK_OLLAMA"
            )
            self._record_event(
                stage=stage,
                level="error",
                message=f"No runnable LLM providers configured ({detail}).",
                provider=None,
            )
            log_structured(
                self._logger,
                level="error",
                event="no_providers_configured",
                run_id=self._run_id,
                stage=stage,
                ok=False,
                error_code="PROVIDER_UNAVAILABLE",
                detail=detail,
            )
            raise ProviderUnavailableError(f"No runnable LLM providers configured ({detail}).")

        switched_from: list[str] = []
        total_attempts = 0
        forced_provider: str | None = None
        forced_prev_until: float | None = None
        last_provider: str | None = None
        last_detail: str | None = None
        all_cooling_skipped: list[str] = []

        for recovery_attempt in range(MAX_RATE_LIMIT_RECOVERY_ATTEMPTS + 1):
            short_waits: list[tuple[float, str]] = []
            pass_cooling_skipped: list[str] = []

            for idx, provider in enumerate(self._providers):
                is_forced = provider.name == forced_provider
                if not is_forced:
                    rem = self._remaining_cooldown(provider.name)
                    if rem > 0.0:
                        switched_from.append(provider.name)
                        pass_cooling_skipped.append(provider.name)
                        if last_provider is None:
                            last_provider = provider.name
                        if rem <= MAX_RATE_LIMIT_RECOVERY_WAIT_SECONDS:
                            short_waits.append((rem, provider.name))
                        continue

                lock_ctx = self._recovery_lock if is_forced else nullcontext()
                with lock_ctx:
                    if is_forced and not self._clear_provider_cooldown(
                        provider.name, expected_until=forced_prev_until
                    ):
                        rem = self._remaining_cooldown(provider.name)
                        if rem > 0.0:
                            pass_cooling_skipped.append(provider.name)
                            last_provider = provider.name
                            if rem <= MAX_RATE_LIMIT_RECOVERY_WAIT_SECONDS:
                                short_waits.append((rem, provider.name))
                            continue

                    outcome, attempts, short_wait, failure_detail = self._try_provider(
                        provider=provider,
                        remaining_providers=self._providers[idx + 1 :],
                        stage=stage,
                        system=system,
                        user=user,
                        schema=schema,
                        timeout_s=timeout_s,
                        recovery_attempt=recovery_attempt,
                        forced_provider=forced_provider,
                        switched_from=switched_from,
                    )
                    total_attempts += attempts
                    if outcome is not None:
                        parsed, meta = outcome
                        return parsed, RouterMeta(
                            provider=meta.provider,
                            model=meta.model,
                            prompt_tokens=meta.prompt_tokens,
                            completion_tokens=meta.completion_tokens,
                            latency_ms=meta.latency_ms,
                            attempts=total_attempts,
                            switched_from=meta.switched_from,
                        )
                    last_provider = provider.name
                    if failure_detail:
                        last_detail = failure_detail
                    if short_wait is not None:
                        short_waits.append((short_wait, provider.name))

            all_cooling_skipped = pass_cooling_skipped
            if short_waits and recovery_attempt < MAX_RATE_LIMIT_RECOVERY_ATTEMPTS:
                wait_s, target = min(short_waits, key=lambda item: item[0])
                forced_prev_until = self._cooldown_until(target)
                self._record_event(
                    stage=stage,
                    level="info",
                    message=(
                        f"{target} rate-limited (429); "
                        f"retrying after {int(round(wait_s))}s cooldown."
                    ),
                    provider=target,
                )
                self._sleep(wait_s)
                forced_provider = target
                continue
            break

        if total_attempts == 0 and all_cooling_skipped:
            providers_str = ", ".join(dict.fromkeys(all_cooling_skipped))
            last_detail = (
                last_detail
                or f"All configured providers cooling down ({providers_str}); retry shortly."
            )
            self._record_event(
                stage=stage,
                level="error",
                message=last_detail,
                provider=last_provider,
            )
        raise ProviderUnavailableError(
            last_detail or "Models are busy; try again.",
            provider=last_provider,
        )

    def transcribe(self, audio_path: str | Path, *, timeout_s: float = 60.0) -> str:
        """Transcribe audio using configured Groq Whisper provider."""
        groq = next((p for p in self._providers if isinstance(p, GroqProvider)), None)
        if groq is None and self._settings.groq_api_key and self._settings.model_transcribe_groq:
            groq = GroqProvider(
                api_key=self._settings.groq_api_key,
                model=self._settings.model_extract_fallback_groq,
                transcribe_model=self._settings.model_transcribe_groq,
                tpm_limit=self._settings.groq_tpm_limit,
                clock_fn=self._clock,
                sleep_fn=self._sleep,
            )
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
