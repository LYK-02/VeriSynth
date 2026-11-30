"""Structured JSON stdout logging that never logs secrets, prompts, completions, or text."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

_SECRET_PATTERN = re.compile(
    r"(AIza[0-9A-Za-z_-]{20,}|gsk_[0-9A-Za-z]{12,}|nvapi-[0-9A-Za-z_-]{12,}|"
    r"sk-or-v1-[0-9a-fA-F]{12,}|sk-proj-[0-9A-Za-z_-]{12,}|Bearer\s+[A-Za-z0-9._-]+)"
)


def short_run_hash(run_id: str | None) -> str | None:
    """Return short non-reversible hash of run_id for stdout diagnostics."""
    if not run_id:
        return None
    return hashlib.sha256(run_id.encode("utf-8")).hexdigest()[:12]


def redact_secrets(text: str) -> str:
    """Strip common API key / bearer token patterns from log messages."""
    return _SECRET_PATTERN.sub("[REDACTED]", text)


def get_logger(name: str = "verisynth") -> logging.Logger:
    """Return a logger configured with a stream handler once."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


def log_structured(
    logger: logging.Logger,
    *,
    level: str,
    event: str,
    run_id: str | None = None,
    stage: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    latency_ms: int | None = None,
    ok: bool | None = None,
    error_code: str | None = None,
    detail: str | None = None,
) -> None:
    """Emit one JSON diagnostic record to stdout without prompts, completions, or secrets."""
    payload: dict[str, Any] = {
        "ts": datetime.now(UTC).isoformat(),
        "level": level.upper(),
        "run_id": short_run_hash(run_id),
        "stage": stage,
        "event": event,
        "provider": provider,
        "model": model,
        "latency_ms": latency_ms,
        "ok": ok,
        "error_code": error_code,
    }
    if detail:
        payload["detail"] = redact_secrets(detail)
    log_fn = getattr(logger, level.lower(), logger.info)
    log_fn(json.dumps(payload, ensure_ascii=False))
