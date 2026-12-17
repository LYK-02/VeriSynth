"""Google AI Studio Gemini free-tier provider adapter."""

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

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class GeminiProvider(Provider):
    """Gemini REST API adapter using x-goog-api-key header (never key in URL)."""

    name = "gemini"

    def __init__(
        self,
        *,
        api_key: str,
        model_extract: str,
        model_cluster: str = "",
        base_url: str = GEMINI_API_BASE,
        client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self._model_extract = model_extract
        self._model_cluster = model_cluster
        self._base_url = base_url.rstrip("/")
        self._client = client

    def is_configured(self) -> bool:
        return bool(self._api_key and (self._model_extract or self._model_cluster))

    def model_for_stage(self, stage: str) -> str:
        if stage == "cluster" and self._model_cluster:
            return self._model_cluster
        return self._model_extract or self._model_cluster

    def _post(self, url: str, payload: dict[str, Any], *, timeout_s: float) -> httpx.Response:
        headers = {
            "x-goog-api-key": self._api_key,
            "Content-Type": "application/json",
        }
        if self._client is not None:
            return self._client.post(url, json=payload, headers=headers, timeout=timeout_s)
        with httpx.Client(timeout=timeout_s) as client:
            return client.post(url, json=payload, headers=headers, timeout=timeout_s)

    def complete(
        self,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMCallResult:
        model = self.model_for_stage(stage)
        url = f"{self._base_url}/models/{model}:generateContent"
        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json",
            },
        }
        started = time.monotonic()
        try:
            resp = self._post(url, payload, timeout_s=timeout_s)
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
            parts = body["candidates"][0]["content"]["parts"]
            non_thought = [
                p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought")
            ]
            text = "".join(non_thought) or "".join(
                p.get("text", "") for p in parts if isinstance(p, dict)
            )
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderInvalidResponseError(self.name, "unexpected response payload") from exc

        if not text:
            raise ProviderInvalidResponseError(self.name, "empty candidate text")
        usage = body.get("usageMetadata") if isinstance(body.get("usageMetadata"), dict) else {}
        return LLMCallResult(
            raw_text=text,
            provider=self.name,
            model=model,
            prompt_tokens=int(usage.get("promptTokenCount", 0) or 0),
            completion_tokens=int(usage.get("candidatesTokenCount", 0) or 0),
            latency_ms=latency_ms,
        )
