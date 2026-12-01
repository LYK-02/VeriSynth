"""Shared FastAPI dependencies: SQLite connection, X-Run-Token auth, rate limits, idempotency."""

from __future__ import annotations

import sqlite3
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, Header, Request
from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection
from src.backend.llm.router import ProviderRouter
from src.backend.pipeline.runner import PipelineWorker
from src.backend.pipeline.transcribe import (
    default_audio_dir,
    delete_run_audio_dir,
    delete_staged_audio_file,
    stage_audio_file,
)
from src.backend.security.ratelimit import SlidingWindowRateLimiter
from src.backend.security.tokens import verify_run_token
from src.backend.security.validation import ApiDomainError

IDEMPOTENCY_TTL_SECONDS = 60.0
RateBucket = Literal["read", "write", "create"]

RATE_LIMIT_RULES: dict[RateBucket, tuple[int, float]] = {
    "read": (120, 60.0),
    "write": (20, 60.0),
    "create": (10, 3600.0),
}


class IdempotencyStore:
    """In-memory 60s idempotency response cache scoped per run_id, method, and path."""

    def __init__(self, clock_fn: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock_fn
        self._lock = threading.Lock()
        self._entries: dict[tuple[str, str, str, str], tuple[float, int, dict[str, Any]]] = {}

    def _prune_expired(self, now: float) -> None:
        expired = [k for k, (exp, _code, _body) in self._entries.items() if exp <= now]
        for key in expired:
            del self._entries[key]

    def get(
        self, run_id: str, method: str, path: str, key: str | None
    ) -> tuple[int, dict[str, Any]] | None:
        if not key or not key.strip():
            return None
        now = self._clock()
        compound = (run_id, method.upper(), path, key.strip())
        with self._lock:
            self._prune_expired(now)
            item = self._entries.get(compound)
            if item is None:
                return None
            _exp, status_code, body = item
            return status_code, body

    def put(
        self,
        run_id: str,
        method: str,
        path: str,
        key: str | None,
        status_code: int,
        body: dict[str, Any],
    ) -> None:
        if not key or not key.strip():
            return
        now = self._clock()
        compound = (run_id, method.upper(), path, key.strip())
        with self._lock:
            self._prune_expired(now)
            self._entries[compound] = (now + IDEMPOTENCY_TTL_SECONDS, status_code, body)

    def clear_run(self, run_id: str) -> None:
        with self._lock:
            to_delete = [k for k in self._entries if k[0] == run_id]
            for key in to_delete:
                del self._entries[key]


class AppContainer:
    """Runtime services container attached to FastAPI app.state."""

    def __init__(
        self,
        *,
        settings: Settings,
        fixtures_dir: Path | None = None,
        demo_enabled: bool = True,
        rate_limiter: SlidingWindowRateLimiter | None = None,
        idempotency: IdempotencyStore | None = None,
        router_factory: Callable[[sqlite3.Connection, str], ProviderRouter] | None = None,
        audio_dir: Path | None = None,
    ) -> None:
        self.settings = settings
        self.fixtures_dir = fixtures_dir or (
            Path(__file__).resolve().parents[3] / "tests" / "fixtures"
        )
        self.demo_enabled = demo_enabled
        self.rate_limiter = rate_limiter or SlidingWindowRateLimiter()
        self.idempotency = idempotency or IdempotencyStore()
        self.audio_dir = audio_dir or default_audio_dir()
        self._router_factory = router_factory
        self._scrub_lock = threading.Lock()
        self._scrub_names: dict[str, tuple[str, ...]] = {}
        self.worker = PipelineWorker(
            settings.database_url,
            settings,
            max_concurrent=3,
            router_factory=router_factory,
            audio_dir=self.audio_dir,
            names_to_scrub_lookup=self.get_scrub_names,
            on_transcribe_done=self.clear_scrub_names,
        )

    def create_router(self, conn: sqlite3.Connection, run_id: str) -> ProviderRouter:
        """Instantiate a ProviderRouter using configured test factory or default settings."""
        if self._router_factory is not None:
            return self._router_factory(conn, run_id)
        return ProviderRouter(self.settings, conn=conn, run_id=run_id)

    def set_scrub_names(self, run_id: str, names: list[str]) -> None:
        with self._scrub_lock:
            self._scrub_names[run_id] = tuple(names)

    def get_scrub_names(self, run_id: str) -> tuple[str, ...]:
        with self._scrub_lock:
            return self._scrub_names.get(run_id, ())

    def clear_scrub_names(self, run_id: str) -> None:
        with self._scrub_lock:
            self._scrub_names.pop(run_id, None)

    def stage_audio(self, run_id: str, interview_id: str, ext: str, raw_bytes: bytes) -> Path:
        """Stage uploaded audio bytes outside the database until transcribe finishes."""
        return stage_audio_file(self.audio_dir, run_id, interview_id, ext, raw_bytes)

    def delete_staged_audio(self, run_id: str, interview_id: str) -> None:
        """Delete staged audio bytes for a single interview."""
        delete_staged_audio_file(self.audio_dir, run_id, interview_id)

    def clear_run_ephemeral(self, run_id: str) -> None:
        self.clear_scrub_names(run_id)
        delete_run_audio_dir(self.audio_dir, run_id)
        self.idempotency.clear_run(run_id)


def get_container(request: Request) -> AppContainer:
    """Return runtime AppContainer from FastAPI app.state."""
    return request.app.state.container


def get_db(
    container: Annotated[AppContainer, Depends(get_container)],
) -> Iterator[sqlite3.Connection]:
    """Open and cleanly close a request-scoped SQLite connection."""
    conn = get_connection(container.settings.database_url)
    try:
        yield conn
    finally:
        conn.close()


ContainerDep = Annotated[AppContainer, Depends(get_container)]
DbDep = Annotated[sqlite3.Connection, Depends(get_db)]


def _client_ip(request: Request) -> str:
    if request.client is not None and request.client.host:
        return request.client.host
    return "127.0.0.1"


def rate_limit(bucket: RateBucket) -> Callable[[Request, ContainerDep], None]:
    """Build a FastAPI dependency enforcing per-IP sliding-window limits."""
    limit, window = RATE_LIMIT_RULES[bucket]

    def _dependency(request: Request, container: ContainerDep) -> None:
        retry_after = container.rate_limiter.check(bucket, _client_ip(request), limit, window)
        if retry_after > 0:
            raise ApiDomainError(
                "RATE_LIMITED",
                f"Slow down; retry after {retry_after}s.",
                status_code=429,
                retryable=True,
                headers={"Retry-After": str(retry_after)},
            )

    return _dependency


def require_run_access(
    run_id: str,
    conn: DbDep,
    x_run_token: Annotated[str, Header(alias="X-Run-Token")] = "",
) -> dict[str, Any]:
    """Authorize request via constant-time token check; wrong token returns RUN_NOT_FOUND."""
    run = repositories.get_run(conn, run_id)
    if run is None or not verify_run_token(x_run_token, str(run["token_hash"])):
        raise ApiDomainError("RUN_NOT_FOUND", "Run not found.", status_code=404)

    if str(run["state"]) == "expired" or str(run["expires_at"]) < repositories.utc_now_iso():
        raise ApiDomainError("RUN_EXPIRED", "This run has expired.", status_code=410)
    return run


RunDep = Annotated[dict[str, Any], Depends(require_run_access)]


def handle_repo_error(exc: Exception) -> ApiDomainError:
    """Translate repository exceptions into documented API domain errors."""
    if isinstance(exc, repositories.VersionConflictError):
        return ApiDomainError(
            "VERSION_CONFLICT",
            "Theme was updated elsewhere; refreshed.",
            status_code=409,
            retryable=True,
        )
    if isinstance(exc, repositories.RepositoryRuleError):
        return ApiDomainError(exc.code, exc.message, status_code=exc.status_code)
    raise exc
