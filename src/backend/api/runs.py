"""Run lifecycle endpoints: create, status, start, retry, delete."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel, Field
from src.backend.api.deps import ContainerDep, DbDep, RunDep, rate_limit
from src.backend.db import repositories
from src.backend.llm.router import clear_cooldowns
from src.backend.pipeline.runner import PipelineStageError
from src.backend.security.tokens import generate_run_token, hash_run_token
from src.backend.security.validation import (
    ApiDomainError,
    validate_consent,
    validate_hypotheses,
    validate_names_to_scrub,
)

router = APIRouter(tags=["runs"])

PROGRESS_BY_STATE: dict[str, int] = {
    "created": 0,
    "ingesting": 15,
    "scrubbing": 25,
    "transcribing": 40,
    "extracting": 60,
    "verifying": 80,
    "clustering": 90,
    "awaiting_review": 100,
    "locked": 100,
    "generating_brief": 100,
    "complete": 100,
    "failed_retryable": 0,
    "failed_final": 0,
}

STATE_TO_STAGE: dict[str, str] = {
    "ingesting": "ingest",
    "scrubbing": "scrub",
    "transcribing": "transcribe",
    "extracting": "extract",
    "verifying": "verify",
    "clustering": "cluster",
}


class CreateRunRequest(BaseModel):
    """POST /api/runs body."""

    hypotheses: list[str]
    consent: bool = False
    names_to_scrub: list[str] = Field(default_factory=list)


@router.post(
    "/runs",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("create"))],
)
def create_run(
    payload: CreateRunRequest,
    container: ContainerDep,
    conn: DbDep,
) -> dict[str, str]:
    """Create a run with 1-3 hypotheses, explicit consent, and one-time 128-bit token."""
    validate_consent(payload.consent)
    hypotheses = validate_hypotheses(payload.hypotheses)
    scrub_names = validate_names_to_scrub(payload.names_to_scrub)

    run_id = str(uuid.uuid4())
    raw_token = generate_run_token()
    token_hash = hash_run_token(raw_token)

    repositories.create_run(
        conn,
        run_id=run_id,
        token_hash=token_hash,
        hypotheses=[(str(uuid.uuid4()), text) for text in hypotheses],
        consent_at=repositories.utc_now_iso(),
        ttl_hours=container.settings.run_ttl_hours,
        is_demo=False,
    )
    if scrub_names:
        container.set_scrub_names(run_id, scrub_names)

    return {"run_id": run_id, "token": raw_token}


@router.get("/runs/{run_id}", dependencies=[Depends(rate_limit("read"))])
def get_run_status(
    run_id: str,
    run: RunDep,
    conn: DbDep,
) -> dict[str, Any]:
    """Return run state, progress %, current stage, active provider, counts, and last 20 events."""
    state = str(run["state"])
    interviews = repositories.list_interviews(conn, run_id)
    ready_cnt = sum(1 for iv in interviews if iv["status"] == "ready")
    too_short_cnt = sum(1 for iv in interviews if iv["status"] == "too_short")
    claim_counts = repositories.count_claims_by_verification(conn, run_id)
    themes = repositories.list_themes(conn, run_id)
    active_theme_cnt = sum(1 for t in themes if t["status"] in repositories.ACTIVE_THEME_STATUSES)
    events = repositories.list_run_events(conn, run_id, limit=20)
    provider_in_use: str | None = None
    for event in reversed(events):
        if event.get("provider"):
            provider_in_use = str(event["provider"])
            break
    if provider_in_use is None:
        provider_in_use = repositories.get_latest_run_provider(conn, run_id)

    return {
        "run_id": run_id,
        "state": state,
        "stage": STATE_TO_STAGE.get(state) or run.get("failed_stage"),
        "failed_stage": run.get("failed_stage"),
        "error_code": run.get("error_code"),
        "progress": PROGRESS_BY_STATE.get(state, 0),
        "provider": provider_in_use,
        "version": int(run["version"]),
        "is_demo": bool(run["is_demo"]),
        "counts": {
            "interviews_total": len(interviews),
            "ready_interviews": ready_cnt,
            "too_short_interviews": too_short_cnt,
            "claims_total": claim_counts["verified"] + claim_counts["unverified"],
            "verified_claims": claim_counts["verified"],
            "unverified_claims": claim_counts["unverified"],
            "active_themes": active_theme_cnt,
        },
        "events": events,
    }


@router.post(
    "/runs/{run_id}/start",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limit("write"))],
)
def start_run(
    run_id: str,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
) -> dict[str, str]:
    """Start background pipeline once >=5 ready interviews and >=1 hypothesis exist."""
    if str(run["state"]) != "created":
        raise ApiDomainError(
            "ALREADY_STARTED",
            "Run has already started.",
            status_code=409,
        )
    hyps = repositories.list_hypotheses(conn, run_id)
    if not hyps:
        raise ApiDomainError(
            "VALIDATION_ERROR",
            "At least 1 hypothesis is required to start.",
            status_code=422,
        )
    interviews = repositories.list_interviews(conn, run_id)
    ready_count = sum(1 for iv in interviews if iv["status"] == "ready")
    pending_audio = sum(
        1 for iv in interviews if iv["source_type"] == "audio" and iv["status"] == "pending"
    )
    if ready_count + pending_audio < 5:
        raise ApiDomainError(
            "NOT_ENOUGH_INTERVIEWS",
            f"Need 5-25 ready interviews before starting (found {ready_count}).",
            status_code=400,
        )

    container.idempotency.clear_run(run_id)
    try:
        container.worker.submit(run_id)
    except PipelineStageError as exc:
        raise ApiDomainError(exc.code, exc.message, status_code=409) from exc

    return {"run_id": run_id, "state": str(run["state"])}


@router.post(
    "/runs/{run_id}/retry",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(rate_limit("write"))],
)
def retry_run(
    run_id: str,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
) -> dict[str, Any]:
    """Retry a failed_retryable pipeline run starting at its failed_stage."""
    if str(run["state"]) != "failed_retryable" or not run.get("failed_stage"):
        raise ApiDomainError(
            "NOT_RETRYABLE",
            "Run is not in a retryable failed state.",
            status_code=409,
        )
    failed_stage = str(run["failed_stage"])
    repositories.record_retry_decision(conn, run_id=run_id, failed_stage=failed_stage)
    clear_cooldowns()
    try:
        container.worker.submit(run_id)
    except PipelineStageError as exc:
        raise ApiDomainError(exc.code, exc.message, status_code=409) from exc

    return {"run_id": run_id, "state": "failed_retryable", "resume_stage": failed_stage}


@router.delete(
    "/runs/{run_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(rate_limit("write"))],
)
def delete_run(
    run_id: str,
    _run: RunDep,
    container: ContainerDep,
    conn: DbDep,
) -> Response:
    """Cascade-delete a run and clear all ephemeral in-memory state."""
    deleted = repositories.delete_run(conn, run_id)
    container.clear_run_ephemeral(run_id)
    if not deleted:
        raise ApiDomainError("RUN_NOT_FOUND", "Run not found.", status_code=404)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
