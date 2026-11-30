"""Cryptographic 128-bit run token generation and constant-time verification."""

from __future__ import annotations

import secrets

from src.backend.db import repositories


def generate_run_token() -> str:
    """Return a URL-safe 128-bit random run token (returned to creator once)."""
    return secrets.token_urlsafe(16)


def hash_run_token(raw_token: str) -> str:
    """Hash a run token using SHA-256 hex digest for storage at rest."""
    return repositories.hash_token(raw_token)


def verify_run_token(raw_token: str, stored_hash: str) -> bool:
    """Verify a raw token against stored hash in constant time."""
    if not raw_token or not stored_hash:
        return False
    return repositories.verify_token(raw_token, stored_hash)
