"""Groq OpenAI-compatible LLM and Whisper transcription provider with TPM bucket."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path

import httpx
from src.backend.llm.base import (
    DEFAULT_TIMEOUT_SECONDS,
    LLMCallResult,
    OpenAICompatibleProvider,
    ProviderInvalidResponseError,
    ProviderRateLimitError,
    ProviderTransientError,
    parse_retry_after,
)

GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class GroqTokenBucket:
    """Sliding 60s token-per-minute limiter to stay under GROQ_TPM_LIMIT."""

    def __init__(
        self,
        tpm_limit: int,
        *,
        clock_fn: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self._tpm_limit = max(1, tpm_limit)
        self._clock = clock_fn
        self._sleep = sleep_fn
        self._lock = threading.Lock()
        self._events: deque[tuple[float, int]] = deque()

    def _prune(self, now: float) -> int:
        cutoff = now - 60.0
        while self._events and self._events[0][0] <= cutoff:
            self._events.popleft()
        return sum(tok for _, tok in self._events)

    def acquire(self, estimated_tokens: int) -> float:
        """Reserve token budget, sleeping if rolling 60s usage would exceed limit."""
        needed = min(max(1, estimated_tokens), self._tpm_limit)
        slept = 0.0
        while True:
            with self._lock:
                now = self._clock()
                used = self._prune(now)
                if used + needed <= self._tpm_limit or not self._events:
                    self._events.append((now, needed))
                    return slept
                oldest_ts, _ = self._events[0]
                wait_s = max(0.01, 60.0 - (now - oldest_ts))
            self._sleep(wait_s)
            slept += wait_s


class GroqProvider(OpenAICompatibleProvider):
    """Groq fallback LLM and Whisper transcription adapter."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        transcribe_model: str = "",
        tpm_limit: int = 6000,
        base_url: str = GROQ_BASE_URL,
        client: httpx.Client | None = None,
        clock_fn: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        super().__init__(
            name="groq",
            api_key=api_key,
            base_url=base_url,
            model=model,
            client=client,
        )
        self._transcribe_model = transcribe_model
        self._bucket = GroqTokenBucket(tpm_limit, clock_fn=clock_fn, sleep_fn=sleep_fn)

    def complete(
        self,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMCallResult:
        estimated = math.ceil(len(f"{system} {user}".split()) * 1.35) + 256
        self._bucket.acquire(estimated)
        return super().complete(stage, system, user, timeout_s=timeout_s)

    def transcribe(
        self,
        audio_path: str | Path,
        *,
        timeout_s: float = 60.0,
    ) -> str:
        """Transcribe an audio file via Groq Whisper using MODEL_TRANSCRIBE_GROQ."""
        if not (self._api_key and self._transcribe_model):
            raise ProviderInvalidResponseError(self.name, "transcription model or key missing")
        path = Path(audio_path)
        url = f"{self._base_url}/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self._api_key}"}
        mime_by_ext = {
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".m4a": "audio/mp4",
        }
        mime_type = mime_by_ext.get(path.suffix.lower(), "application/octet-stream")

        try:
            with path.open("rb") as fh:
                files = {"file": (path.name, fh, mime_type)}
                data = {"model": self._transcribe_model}
                if self._client is not None:
                    resp = self._client.post(
                        url, headers=headers, files=files, data=data, timeout=timeout_s
                    )
                else:
                    with httpx.Client(timeout=timeout_s) as client:
                        resp = client.post(
                            url, headers=headers, files=files, data=data, timeout=timeout_s
                        )
        except httpx.TimeoutException as exc:
            raise ProviderTransientError(self.name, "transcription timed out") from exc
        except httpx.HTTPError as exc:
            raise ProviderTransientError(self.name, type(exc).__name__) from exc

        if resp.status_code == 429:
            raise ProviderRateLimitError(self.name, parse_retry_after(resp.headers))
        if resp.status_code >= 500:
            raise ProviderTransientError(
                self.name, f"HTTP {resp.status_code}", status_code=resp.status_code
            )
        if resp.status_code >= 400:
            raise ProviderInvalidResponseError(self.name, f"HTTP {resp.status_code}")

        try:
            text = resp.json().get("text")
        except ValueError as exc:
            raise ProviderInvalidResponseError(self.name, "invalid transcription JSON") from exc
        if not isinstance(text, str):
            raise ProviderInvalidResponseError(self.name, "missing transcription text")
        return text
