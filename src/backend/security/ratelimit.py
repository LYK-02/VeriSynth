"""Lightweight thread-safe sliding-window per-IP rate limiter (no extra dependencies)."""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable


class SlidingWindowRateLimiter:
    """Enforces per-(bucket, client_ip) sliding-window request caps."""

    def __init__(self, clock_fn: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock_fn
        self._lock = threading.Lock()
        self._buckets: dict[tuple[str, str], deque[float]] = {}

    def check(self, bucket: str, client_ip: str, limit: int, window_seconds: float) -> int:
        """Record request if under limit; return 0 if allowed else Retry-After seconds."""
        now = self._clock()
        cutoff = now - window_seconds
        key = (bucket, client_ip)
        with self._lock:
            q = self._buckets.setdefault(key, deque())
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, math.ceil((q[0] + window_seconds) - now))
                return retry_after
            q.append(now)
            return 0
