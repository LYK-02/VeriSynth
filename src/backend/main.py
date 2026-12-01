"""FastAPI application factory, middleware, error mapping, and lifespan worker/purge."""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from src.backend.api import brief, demo, health, interviews, review, runs
from src.backend.api.deps import AppContainer, IdempotencyStore
from src.backend.config import Settings, load_settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db
from src.backend.llm.router import ProviderRouter
from src.backend.pipeline.runner import mark_interrupted_runs
from src.backend.security.ratelimit import SlidingWindowRateLimiter
from src.backend.security.validation import ApiDomainError
from src.backend.util.logging import get_logger, log_structured

PURGE_INTERVAL_SECONDS = 1800.0


def create_app(
    settings: Settings | None = None,
    *,
    require_provider: bool = True,
    fixtures_dir: Path | None = None,
    demo_enabled: bool = True,
    rate_limiter: SlidingWindowRateLimiter | None = None,
    idempotency: IdempotencyStore | None = None,
    router_factory: Callable[[sqlite3.Connection, str], ProviderRouter] | None = None,
    validate_on_startup: bool | None = None,
    audio_dir: Path | None = None,
) -> FastAPI:
    """Build and configure the FastAPI application strictly matching API_SPECIFICATION.md."""
    resolved_settings = settings or load_settings(
        dotenv_path=Path(".env"),
        require_provider=require_provider,
    )
    must_validate_lifespan = (
        validate_on_startup if validate_on_startup is not None else require_provider
    )
    container = AppContainer(
        settings=resolved_settings,
        fixtures_dir=fixtures_dir,
        demo_enabled=demo_enabled,
        rate_limiter=rate_limiter,
        idempotency=idempotency,
        router_factory=router_factory,
        audio_dir=audio_dir,
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if must_validate_lifespan and not container.settings.has_any_llm_provider():
            from src.backend.config import ConfigError

            raise ConfigError(
                "PROVIDER_UNAVAILABLE",
                "At least one LLM provider key or OLLAMA_BASE_URL must be configured at startup.",
            )

        init_db(container.settings.database_url)
        boot_conn = get_connection(container.settings.database_url)
        try:
            mark_interrupted_runs(boot_conn)
            boot_purged_ids = repositories.purge_expired_run_ids(boot_conn)
            for purged_id in boot_purged_ids:
                container.clear_run_ephemeral(purged_id)
            if boot_purged_ids:
                log_structured(
                    get_logger("verisynth.purge"),
                    level="info",
                    event="ttl_purge_startup",
                    detail=f"purged={len(boot_purged_ids)}",
                )
        finally:
            boot_conn.close()

        stop_event = threading.Event()

        def _purge_loop() -> None:
            while not stop_event.wait(PURGE_INTERVAL_SECONDS):
                purge_conn = get_connection(container.settings.database_url)
                try:
                    purged_ids = repositories.purge_expired_run_ids(purge_conn)
                    for purged_id in purged_ids:
                        container.clear_run_ephemeral(purged_id)
                    if purged_ids:
                        log_structured(
                            get_logger("verisynth.purge"),
                            level="info",
                            event="ttl_purge",
                            detail=f"purged={len(purged_ids)}",
                        )
                finally:
                    purge_conn.close()

        purge_thread = threading.Thread(
            target=_purge_loop,
            name="verisynth-ttl-purge",
            daemon=True,
        )
        purge_thread.start()
        try:
            yield
        finally:
            stop_event.set()
            purge_thread.join(timeout=2.0)
            container.worker.shutdown(wait=True)

    application = FastAPI(
        title="VeriSynth API",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.container = container

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.allowed_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Run-Token", "Idempotency-Key"],
    )

    @application.middleware("http")
    async def add_security_headers(request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
        return response

    @application.exception_handler(ApiDomainError)
    async def api_domain_error_handler(_request: Request, exc: ApiDomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "retryable": exc.retryable,
                }
            },
            headers=exc.headers,
        )

    @application.exception_handler(RequestValidationError)
    async def request_validation_error_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        summary = "Invalid request parameters."
        if errors:
            first = errors[0]
            loc = ".".join(str(part) for part in first.get("loc", ()))
            msg = str(first.get("msg", "Invalid input"))
            summary = f"{loc}: {msg}" if loc else msg
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": summary,
                    "retryable": False,
                }
            },
        )

    api_router = APIRouter(prefix="/api")
    api_router.include_router(health.router)
    api_router.include_router(runs.router)
    api_router.include_router(interviews.router)
    api_router.include_router(review.router)
    api_router.include_router(brief.router)
    api_router.include_router(demo.router)
    application.include_router(api_router)
    return application


# Default ASGI entry point for `uvicorn src.backend.main:app`.
app = create_app(require_provider=False, validate_on_startup=True)
