"""Base provider protocol, OpenAI-compatible HTTP helper, errors, and MockProvider."""

from __future__ import annotations

import json
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import httpx

DEFAULT_TIMEOUT_SECONDS = 90.0
DEFAULT_RETRY_AFTER_SECONDS = 60.0


class ProviderError(Exception):
    """Base error raised by LLM provider adapters (never contains secrets or prompts)."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        status_code: int | None = None,
        retry_after: float | None = None,
        retryable: bool = True,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        self.retryable = retryable


class ProviderRateLimitError(ProviderError):
    """Raised on HTTP 429 rate-limit responses."""

    def __init__(self, provider: str, retry_after: float = DEFAULT_RETRY_AFTER_SECONDS) -> None:
        super().__init__(
            "RATE_LIMITED",
            f"Provider {provider} returned HTTP 429.",
            status_code=429,
            retry_after=retry_after,
            retryable=True,
        )


class ProviderTransientError(ProviderError):
    """Raised on HTTP 5xx, connection errors, or request timeouts."""

    def __init__(self, provider: str, message: str, *, status_code: int | None = None) -> None:
        super().__init__(
            "PROVIDER_UNAVAILABLE",
            f"Provider {provider} transient error: {message}",
            status_code=status_code,
            retryable=True,
        )


class ProviderInvalidResponseError(ProviderError):
    """Raised when a provider returns malformed JSON, HTTP 4xx, or missing content fields."""

    def __init__(
        self,
        provider: str,
        message: str,
        *,
        status_code: int | None = None,
    ) -> None:
        super().__init__(
            "PROVIDER_UNAVAILABLE",
            f"Provider {provider} invalid response: {message}",
            status_code=status_code,
            retryable=True,
        )


class ProviderUnavailableError(ProviderError):
    """Raised when all configured providers fail or are cooling down."""

    def __init__(
        self,
        message: str = "Models are busy; try again.",
        *,
        provider: str | None = None,
    ) -> None:
        super().__init__("PROVIDER_UNAVAILABLE", message, status_code=503, retryable=True)
        self.provider = provider


@dataclass(frozen=True)
class LLMCallResult:
    """Raw completion output and usage metadata returned by a single provider call."""

    raw_text: str
    provider: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0


@dataclass(frozen=True)
class RouterMeta:
    """Summary metadata returned alongside validated schema output from ProviderRouter."""

    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    attempts: int
    switched_from: tuple[str, ...] = ()


def parse_retry_after(
    headers: Mapping[str, str], default: float = DEFAULT_RETRY_AFTER_SECONDS
) -> float:
    """Parse numeric Retry-After header seconds with safe fallback."""
    raw = headers.get("Retry-After") or headers.get("retry-after")
    if not raw:
        return default
    try:
        parsed = float(raw.strip())
    except ValueError:
        return default
    return parsed if parsed > 0 else default


class Provider(ABC):
    """Abstract interface implemented by every model provider adapter."""

    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True when credential/endpoint and model ID are available."""

    @abstractmethod
    def model_for_stage(self, stage: str) -> str:
        """Return environment-configured model identifier for the given stage."""

    @abstractmethod
    def complete(
        self,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMCallResult:
        """Execute one completion request and return raw text + token/latency metadata."""


class OpenAICompatibleProvider(Provider):
    """Shared HTTP client for OpenAI-compatible /chat/completions providers."""

    def __init__(
        self,
        *,
        name: str,
        api_key: str,
        base_url: str,
        model: str,
        extra_headers: Mapping[str, str] | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self.name = name
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._extra_headers = dict(extra_headers or {})
        self._client = client

    def is_configured(self) -> bool:
        return bool(self._api_key and self._base_url and self._model)

    def model_for_stage(self, stage: str) -> str:
        return self._model

    def _post_chat(
        self,
        payload: dict[str, Any],
        *,
        timeout_s: float,
    ) -> httpx.Response:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            **self._extra_headers,
        }
        url = f"{self._base_url}/chat/completions"
        if self._client is not None:
            return self._client.post(url, json=payload, headers=headers, timeout=timeout_s)
        with httpx.Client(timeout=timeout_s) as client:
            return client.post(url, json=payload, headers=headers, timeout=timeout_s)

    def _build_payload(self, stage: str, model: str, system: str, user: str) -> dict[str, Any]:
        """Build OpenAI-compatible /chat/completions request body."""
        return {
            "model": model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }

    def complete(
        self,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMCallResult:
        model = self.model_for_stage(stage)
        payload = self._build_payload(stage, model, system, user)
        started = time.monotonic()
        try:
            resp = self._post_chat(payload, timeout_s=timeout_s)
        except httpx.TimeoutException as exc:
            raise ProviderTransientError(self.name, "request timed out") from exc
        except httpx.HTTPError as exc:
            raise ProviderTransientError(self.name, type(exc).__name__) from exc

        latency_ms = max(0, int((time.monotonic() - started) * 1000))
        if resp.status_code == 429:
            # Cap missing Retry-After wait to 8s so burst 429s do not lock out single-provider runs.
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
            content = body["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderInvalidResponseError(self.name, "unexpected response payload") from exc

        if not isinstance(content, str):
            raise ProviderInvalidResponseError(self.name, "message content must be text")
        usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
        return LLMCallResult(
            raw_text=content,
            provider=self.name,
            model=model,
            prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
            completion_tokens=int(usage.get("completion_tokens", 0) or 0),
            latency_ms=latency_ms,
        )


class MockProvider(Provider):
    """Deterministic test provider returning fixture JSON or scripted responses."""

    def __init__(
        self,
        *,
        name: str = "mock",
        model: str = "mock-model",
        responses: Sequence[str | Exception] | None = None,
        handler: Callable[[str, str, str], str] | None = None,
    ) -> None:
        self.name = name
        self._model = model
        self._responses = list(responses or [])
        self._handler = handler
        self._lock = threading.Lock()
        self.calls: list[tuple[str, str, str]] = []

    def is_configured(self) -> bool:
        return True

    def model_for_stage(self, stage: str) -> str:
        return self._model

    def complete(
        self,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMCallResult:
        with self._lock:
            self.calls.append((stage, system, user))
            item: str | Exception | None = None
            if self._handler is None and self._responses:
                item = self._responses.pop(0)

        if self._handler is not None:
            raw_text = self._handler(stage, system, user)
        elif item is not None:
            if isinstance(item, Exception):
                raise item
            raw_text = item
        else:
            raw_text = json.dumps({"claims": []})
        return LLMCallResult(
            raw_text=raw_text,
            provider=self.name,
            model=self._model,
            prompt_tokens=max(1, len(user.split())),
            completion_tokens=max(1, len(raw_text.split())),
            latency_ms=1,
        )
