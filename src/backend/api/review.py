"""Review Gate APIs: review payload, decision/undo, merge, split, rename, lock, audit."""

from __future__ import annotations

import json
import sqlite3
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from src.backend.api.deps import (
    ContainerDep,
    DbDep,
    RunDep,
    handle_repo_error,
    rate_limit,
)
from src.backend.db import repositories
from src.backend.security.validation import (
    ApiDomainError,
    validate_decision_note,
    validate_theme_title,
)

router = APIRouter(tags=["review"])

IdempotencyKeyHeader = Annotated[str | None, Header(alias="Idempotency-Key")]


class DecisionRequest(BaseModel):
    """POST /api/runs/{id}/themes/{tid}/decision body."""

    action: Literal["approve", "reject", "undo", "propose"]
    expected_version: int
    note: str | None = None


class MergeThemesRequest(BaseModel):
    """POST /api/runs/{id}/themes/merge body."""

    theme_ids: list[str]
    new_title: str
    expected_versions: dict[str, int] | list[int]
    note: str | None = None


class SplitGroupInput(BaseModel):
    """One child theme group inside POST /api/runs/{id}/themes/{tid}/split."""

    title: str
    claim_ids: list[str] = Field(default_factory=list)


class SplitThemeRequest(BaseModel):
    """POST /api/runs/{id}/themes/{tid}/split body."""

    groups: list[SplitGroupInput]
    expected_version: int
    note: str | None = None


class RenameThemeRequest(BaseModel):
    """PATCH /api/runs/{id}/themes/{tid} body."""

    title: str
    expected_version: int
    note: str | None = None


class LockReviewRequest(BaseModel):
    """POST /api/runs/{id}/lock optional body."""

    note: str | None = None
    expected_version: int | None = None


def _require_review_readable(run: dict[str, Any]) -> None:
    if str(run["state"]) not in ("awaiting_review", "locked", "generating_brief", "complete"):
        raise ApiDomainError(
            "NOT_READY",
            "Run has not finished processing yet.",
            status_code=409,
        )


def _require_review_writable(run: dict[str, Any]) -> None:
    state = str(run["state"])
    if state in ("locked", "generating_brief", "complete"):
        raise ApiDomainError(
            "ALREADY_STARTED",
            "Review is already locked and read-only.",
            status_code=409,
        )
    if state != "awaiting_review":
        raise ApiDomainError(
            "NOT_READY",
            "Run must be in awaiting_review before making review decisions.",
            status_code=409,
        )


def _slice_quote_context(scrubbed_text: str, start: int | None, end: int | None) -> str:
    if start is None or end is None or start < 0 or end <= start:
        return scrubbed_text[:600]
    ctx_start = max(0, start - 300)
    ctx_end = min(len(scrubbed_text), end + 300)
    return scrubbed_text[ctx_start:ctx_end]


def _serialize_claim(row: dict[str, Any]) -> dict[str, Any]:
    start = row.get("start_char")
    end = row.get("end_char")
    scrubbed = str(row.get("scrubbed_text", ""))
    return {
        "id": str(row["id"]),
        "participant_id": str(row["participant_id"]),
        "type": str(row["claim_type"]),
        "summary": str(row["summary"]),
        "quote": str(row["quote"]),
        "start": start,
        "end": end,
        "hypothesis_id": row.get("hypothesis_id"),
        "stance": row.get("stance"),
        "context": _slice_quote_context(scrubbed, start, end),
    }


def _serialize_theme_with_counts(
    conn: sqlite3.Connection,
    run_id: str,
    theme_row: dict[str, Any],
) -> dict[str, Any]:
    tid = str(theme_row["id"])
    ready_total = repositories.count_ready_interviews(conn, run_id)
    count_map = {t["theme_id"]: t for t in repositories.count_theme_participants(conn, run_id)}
    claims_map = repositories.list_claims_for_active_themes(conn, run_id)
    counts = count_map.get(tid)
    unique_cnt = int(counts["unique_participants"]) if counts else 0
    share = float(counts["share"]) if counts else 0.0
    weak = bool(counts["weak"]) if counts else (ready_total > 0)
    return {
        "id": tid,
        "title": str(theme_row["title"]),
        "description": str(theme_row.get("description", "")),
        "status": str(theme_row["status"]),
        "origin": str(theme_row["origin"]),
        "version": int(theme_row["version"]),
        "unique_participants": unique_cnt,
        "total_interviewees": ready_total,
        "share": share,
        "weak": weak,
        "claims": [_serialize_claim(c) for c in claims_map.get(tid, [])],
    }


@router.get("/runs/{run_id}/review", dependencies=[Depends(rate_limit("read"))])
def get_review_payload(
    run_id: str,
    run: RunDep,
    conn: DbDep,
) -> dict[str, Any]:
    """Return active themes with SQL counts, verified claims, hypothesis audit, unverified tray."""
    _require_review_readable(run)
    ready_total = repositories.count_ready_interviews(conn, run_id)
    hyps = repositories.audit_hypotheses(conn, run_id)
    theme_rows = {str(t["id"]): t for t in repositories.list_themes(conn, run_id)}
    counts = repositories.count_theme_participants(conn, run_id)
    claims_by_theme = repositories.list_claims_for_active_themes(conn, run_id)
    unverified_rows = repositories.list_unverified_claims(conn, run_id)

    themes_out: list[dict[str, Any]] = []
    for cnt in counts:
        tid = str(cnt["theme_id"])
        row = theme_rows.get(tid, {})
        themes_out.append(
            {
                "id": tid,
                "title": str(cnt["title"]),
                "description": str(row.get("description", "")),
                "status": str(cnt["status"]),
                "origin": str(row.get("origin", "ai")),
                "version": int(cnt["version"]),
                "unique_participants": int(cnt["unique_participants"]),
                "total_interviewees": int(cnt["total_interviewees"]),
                "share": float(cnt["share"]),
                "weak": bool(cnt["weak"]),
                "claims": [_serialize_claim(c) for c in claims_by_theme.get(tid, [])],
            }
        )

    rejected_out = [
        {"id": str(t["id"]), "title": str(t["title"]), "version": int(t["version"])}
        for t in theme_rows.values()
        if str(t["status"]) == "rejected"
    ]

    return {
        "run": {
            "id": run_id,
            "state": str(run["state"]),
            "version": int(run["version"]),
            "total_interviewees": ready_total,
            "locked_at": run.get("locked_at"),
        },
        "hypotheses": [
            {
                "id": str(h["hypothesis_id"]),
                "idx": int(h["idx"]),
                "text": str(h["text"]),
                "verdict": str(h["verdict"]),
                "support": int(h["support"]),
                "contradict": int(h["contradict"]),
                "soft": int(h["soft"]),
                "mixed": int(h["mixed"]),
                "total": int(h["total"]),
            }
            for h in hyps
        ],
        "themes": themes_out,
        "rejected_themes": rejected_out,
        "unverified": [
            {
                "id": str(c["id"]),
                "participant_id": str(c["participant_id"]),
                "type": str(c["claim_type"]),
                "summary": str(c["summary"]),
                "quote": str(c["quote"]),
                "reason": str(c.get("verify_reason") or "not_found"),
            }
            for c in unverified_rows
        ],
    }


@router.post("/runs/{run_id}/themes/merge", dependencies=[Depends(rate_limit("write"))])
def merge_themes(
    run_id: str,
    payload: MergeThemesRequest,
    request: Request,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
    idempotency_key: IdempotencyKeyHeader = None,
) -> Any:
    """Merge >=2 distinct active themes into one new theme + append audit row atomically."""
    cached = container.idempotency.get(run_id, request.method, request.url.path, idempotency_key)
    if cached is not None:
        return JSONResponse(status_code=cached[0], content=cached[1])

    _require_review_writable(run)
    new_title = validate_theme_title(payload.new_title)
    note = validate_decision_note(payload.note)

    if isinstance(payload.expected_versions, list):
        if len(payload.expected_versions) != len(payload.theme_ids):
            raise ApiDomainError(
                "MERGE_INVALID",
                "expected_versions length must match theme_ids length.",
                status_code=422,
            )
        versions_map = dict(zip(payload.theme_ids, payload.expected_versions, strict=True))
    else:
        versions_map = payload.expected_versions

    try:
        merged = repositories.merge_themes_atomic(
            conn,
            run_id=run_id,
            theme_ids=payload.theme_ids,
            new_title=new_title,
            expected_versions=versions_map,
            note=note,
        )
    except (repositories.VersionConflictError, repositories.RepositoryRuleError) as exc:
        raise handle_repo_error(exc) from exc

    body = _serialize_theme_with_counts(conn, run_id, merged)
    container.idempotency.put(run_id, request.method, request.url.path, idempotency_key, 200, body)
    return body


@router.post(
    "/runs/{run_id}/themes/{theme_id}/decision",
    dependencies=[Depends(rate_limit("write"))],
)
def decide_theme(
    run_id: str,
    theme_id: str,
    payload: DecisionRequest,
    request: Request,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
    idempotency_key: IdempotencyKeyHeader = None,
) -> Any:
    """Approve, reject, or undo/propose a theme with optimistic locking + audit log."""
    cached = container.idempotency.get(run_id, request.method, request.url.path, idempotency_key)
    if cached is not None:
        return JSONResponse(status_code=cached[0], content=cached[1])

    _require_review_writable(run)
    note = validate_decision_note(payload.note)

    try:
        updated = repositories.decide_theme_atomic(
            conn,
            run_id=run_id,
            theme_id=theme_id,
            action=payload.action,
            expected_version=payload.expected_version,
            note=note,
        )
    except (repositories.VersionConflictError, repositories.RepositoryRuleError) as exc:
        raise handle_repo_error(exc) from exc

    body = _serialize_theme_with_counts(conn, run_id, updated)
    container.idempotency.put(run_id, request.method, request.url.path, idempotency_key, 200, body)
    return body


@router.post(
    "/runs/{run_id}/themes/{theme_id}/split",
    dependencies=[Depends(rate_limit("write"))],
)
def split_theme(
    run_id: str,
    theme_id: str,
    payload: SplitThemeRequest,
    request: Request,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
    idempotency_key: IdempotencyKeyHeader = None,
) -> Any:
    """Split an active theme into >=2 disjoint claim groups + append audit row atomically."""
    cached = container.idempotency.get(run_id, request.method, request.url.path, idempotency_key)
    if cached is not None:
        return JSONResponse(status_code=cached[0], content=cached[1])

    _require_review_writable(run)
    if len(payload.groups) < 2:
        raise ApiDomainError("SPLIT_INVALID", "Split requires at least 2 groups.", status_code=422)
    note = validate_decision_note(payload.note)
    groups = [(validate_theme_title(g.title), g.claim_ids) for g in payload.groups]

    try:
        created = repositories.split_theme_atomic(
            conn,
            run_id=run_id,
            theme_id=theme_id,
            groups=groups,
            expected_version=payload.expected_version,
            note=note,
        )
    except (repositories.VersionConflictError, repositories.RepositoryRuleError) as exc:
        raise handle_repo_error(exc) from exc

    body = {"themes": [_serialize_theme_with_counts(conn, run_id, row) for row in created]}
    container.idempotency.put(run_id, request.method, request.url.path, idempotency_key, 200, body)
    return body


@router.patch("/runs/{run_id}/themes/{theme_id}", dependencies=[Depends(rate_limit("write"))])
def rename_theme(
    run_id: str,
    theme_id: str,
    payload: RenameThemeRequest,
    request: Request,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
    idempotency_key: IdempotencyKeyHeader = None,
) -> Any:
    """Rename an active theme with version check and append audit decision."""
    cached = container.idempotency.get(run_id, request.method, request.url.path, idempotency_key)
    if cached is not None:
        return JSONResponse(status_code=cached[0], content=cached[1])

    _require_review_writable(run)
    title = validate_theme_title(payload.title)
    note = validate_decision_note(payload.note)

    try:
        updated = repositories.rename_theme_atomic(
            conn,
            run_id=run_id,
            theme_id=theme_id,
            new_title=title,
            expected_version=payload.expected_version,
            note=note,
        )
    except (repositories.VersionConflictError, repositories.RepositoryRuleError) as exc:
        raise handle_repo_error(exc) from exc

    body = _serialize_theme_with_counts(conn, run_id, updated)
    container.idempotency.put(run_id, request.method, request.url.path, idempotency_key, 200, body)
    return body


@router.post("/runs/{run_id}/lock", dependencies=[Depends(rate_limit("write"))])
def lock_review(
    run_id: str,
    request: Request,
    _run: RunDep,
    container: ContainerDep,
    conn: DbDep,
    payload: LockReviewRequest | None = None,
    idempotency_key: IdempotencyKeyHeader = None,
) -> Any:
    """Lock review (fails with UNDECIDED_THEMES if any theme remains proposed)."""
    cached = container.idempotency.get(run_id, request.method, request.url.path, idempotency_key)
    if cached is not None:
        return JSONResponse(status_code=cached[0], content=cached[1])

    note = validate_decision_note(payload.note if payload else None)
    expected_version = payload.expected_version if payload else None

    try:
        updated = repositories.lock_run_atomic(
            conn,
            run_id=run_id,
            note=note,
            expected_version=expected_version,
        )
    except (repositories.VersionConflictError, repositories.RepositoryRuleError) as exc:
        raise handle_repo_error(exc) from exc

    body = {
        "run_id": run_id,
        "state": str(updated["state"]),
        "locked_at": updated["locked_at"],
        "version": int(updated["version"]),
    }
    container.idempotency.put(run_id, request.method, request.url.path, idempotency_key, 200, body)
    return body


@router.get("/runs/{run_id}/audit", dependencies=[Depends(rate_limit("read"))])
def get_audit_log(
    run_id: str,
    _run: RunDep,
    conn: DbDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    """Return append-only decision log ordered chronologically with pagination."""
    rows = repositories.list_decisions(conn, run_id, limit=limit, offset=offset)
    total = repositories.count_decisions(conn, run_id)
    decisions_out = [
        {
            "id": int(row["id"]),
            "run_id": str(row["run_id"]),
            "theme_id": row.get("theme_id"),
            "action": str(row["action"]),
            "before": json.loads(str(row["before_json"])),
            "after": json.loads(str(row["after_json"])),
            "note": row.get("note"),
            "created_at": str(row["created_at"]),
        }
        for row in rows
    ]
    return {"run_id": run_id, "decisions": decisions_out, "total": total}
