"""Optional local Ollama fallback provider adapter."""

from __future__ import annotations

import time
from typing import Any

import httpx
from src.backend.llm.base import (
    DEFAULT_TIMEOUT_SECONDS,
    LLMCallResult,
    Provider,
    ProviderInvalidResponseError,
    ProviderRateLimitError,
    ProviderTransientError,
    parse_retry_after,
)


class OllamaProvider(Provider):
    """Local Ollama /api/chat adapter for offline fallback."""

    name = "ollama"

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        client: httpx.Client | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._client = client

    def is_configured(self) -> bool:
        return bool(self._base_url and self._model)

    def model_for_stage(self, stage: str) -> str:
        return self._model

    def _post(self, payload: dict[str, Any], *, timeout_s: float) -> httpx.Response:
        url = f"{self._base_url}/api/chat"
        if self._client is not None:
            return self._client.post(url, json=payload, timeout=timeout_s)
        with httpx.Client(timeout=timeout_s) as client:
            return client.post(url, json=payload, timeout=timeout_s)

    def complete(
        self,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMCallResult:
        model = self.model_for_stage(stage)
        payload: dict[str, Any] = {
            "model": model,
            "stream": False,
            "options": {"temperature": 0.0},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        started = time.monotonic()
        try:
            resp = self._post(payload, timeout_s=timeout_s)
        except httpx.TimeoutException as exc:
            raise ProviderTransientError(self.name, "request timed out") from exc
        except httpx.HTTPError as exc:
            raise ProviderTransientError(self.name, type(exc).__name__) from exc

        latency_ms = max(0, int((time.monotonic() - started) * 1000))
        if resp.status_code == 429:
            raise ProviderRateLimitError(self.name, parse_retry_after(resp.headers, default=8.0))
        if resp.status_code >= 500:
            raise ProviderTransientError(
                self.name, f"HTTP {resp.status_code}", status_code=resp.status_code
            )
        if resp.status_code >= 400:
            raise ProviderInvalidResponseError(
                self.name, f"HTTP {resp.status_code}", status_code=resp.status_code
            )

        try:
            body = resp.json()
            content = body["message"]["content"]
        except (ValueError, KeyError, TypeError) as exc:
            raise ProviderInvalidResponseError(self.name, "unexpected response payload") from exc

        if not isinstance(content, str):
            raise ProviderInvalidResponseError(self.name, "message content must be text")
        return LLMCallResult(
            raw_text=content,
            provider=self.name,
            model=model,
            prompt_tokens=int(body.get("prompt_eval_count", 0) or 0),
            completion_tokens=int(body.get("eval_count", 0) or 0),
            latency_ms=latency_ms,
        )
