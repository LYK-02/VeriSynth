"""Health check endpoint returning non-secret boolean provider flags."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from src.backend.api.deps import ContainerDep, rate_limit

router = APIRouter(tags=["health"])


@router.get("/health", dependencies=[Depends(rate_limit("read"))])
def get_health(container: ContainerDep) -> dict[str, object]:
    """Liveness and configured provider booleans (never exposes keys or secrets)."""
    return {
        "status": "ok",
        "providers": container.settings.provider_health_flags(),
        "version": "0.1.0",
    }
