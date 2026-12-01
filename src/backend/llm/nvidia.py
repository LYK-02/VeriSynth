"""NVIDIA NIM (build.nvidia.com) free-tier OpenAI-compatible provider with RPM limiter."""

from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any

import httpx
from src.backend.config import DEFAULT_NVIDIA_BASE_URL
from src.backend.llm.base import DEFAULT_TIMEOUT_SECONDS, LLMCallResult, OpenAICompatibleProvider


class NvidiaRateLimiter:
    """Sliding 60s request-per-minute limiter to stay under NVIDIA_RPM_LIMIT."""

    def __init__(
        self,
        rpm_limit: int = 30,
        *,
        clock_fn: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self._rpm_limit = max(1, rpm_limit)
        self._clock = clock_fn
        self._sleep = sleep_fn
        self._lock = threading.Lock()
        self._timestamps: deque[float] = deque()

    def acquire(self) -> float:
        """Reserve one request slot, sleeping if rolling 60s request count reached limit."""
        slept = 0.0
        while True:
            with self._lock:
                now = self._clock()
                cutoff = now - 60.0
                while self._timestamps and self._timestamps[0] <= cutoff:
                    self._timestamps.popleft()
                if len(self._timestamps) < self._rpm_limit:
                    self._timestamps.append(now)
                    return slept
                wait_s = max(0.01, 60.0 - (now - self._timestamps[0]))
            self._sleep(wait_s)
            slept += wait_s


class NvidiaProvider(OpenAICompatibleProvider):
    """NVIDIA NIM OpenAI-compatible provider relying on prompt JSON + Pydantic repair."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = DEFAULT_NVIDIA_BASE_URL,
        rpm_limit: int = 30,
        client: httpx.Client | None = None,
        clock_fn: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        super().__init__(
            name="nvidia",
            api_key=api_key,
            base_url=base_url or DEFAULT_NVIDIA_BASE_URL,
            model=model,
            client=client,
        )
        self._limiter = NvidiaRateLimiter(rpm_limit, clock_fn=clock_fn, sleep_fn=sleep_fn)

    def _build_payload(self, stage: str, model: str, system: str, user: str) -> dict[str, Any]:
        payload = super()._build_payload(stage, model, system, user)
        # Nemotron 3 / 3.5 NIMs are hybrid reasoning models that default to thinking=True
        # (generating ~6k hidden reasoning tokens and causing >30s timeouts). Disable
        # hidden thinking for fast, deterministic structured JSON extraction/clustering.
        if model.lower().startswith("nvidia/nemotron-3"):
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        return payload

    def complete(
        self,
        stage: str,
        system: str,
        user: str,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> LLMCallResult:
        self._limiter.acquire()
        return super().complete(stage, system, user, timeout_s=timeout_s)
