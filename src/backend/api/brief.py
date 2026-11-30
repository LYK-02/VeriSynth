"""Decision brief (stub until T-024) and LLM usage endpoints."""

from __future__ import annotations

import json
import sqlite3
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from src.backend.api.deps import DbDep, RunDep, rate_limit
from src.backend.db import repositories
from src.backend.security.validation import ApiDomainError

router = APIRouter(tags=["brief"])


def _build_stub_brief_payload(conn: sqlite3.Connection, run_id: str) -> dict[str, Any]:
    """Build deterministic pre-T-024 brief payload backed solely by SQL data."""
    hypotheses = repositories.audit_hypotheses(conn, run_id)
    theme_counts = {t["theme_id"]: t for t in repositories.count_theme_participants(conn, run_id)}
    claims_by_theme = repositories.list_claims_for_active_themes(conn, run_id)
    all_themes = repositories.list_themes(conn, run_id)
    decisions = repositories.list_decisions(conn, run_id, limit=200, offset=0)

    rejection_notes: dict[str, str | None] = {}
    for dec in decisions:
        if dec["action"] == "reject" and dec["theme_id"]:
            rejection_notes[str(dec["theme_id"])] = dec.get("note")

    approved_themes: list[dict[str, Any]] = []
    rejected_appendix: list[dict[str, Any]] = []
    for theme in all_themes:
        tid = str(theme["id"])
        status = str(theme["status"])
        if status == "approved":
            counts = theme_counts.get(tid, {})
            quotes = [
                {
                    "id": str(c["id"]),
                    "participant_id": str(c["participant_id"]),
                    "quote": str(c["quote"]),
                }
                for c in claims_by_theme.get(tid, [])
            ]
            approved_themes.append(
                {
                    "id": tid,
                    "title": str(theme["title"]),
                    "unique_participants": int(counts.get("unique_participants", 0)),
                    "total_interviewees": int(counts.get("total_interviewees", 0)),
                    "share": float(counts.get("share", 0.0)),
                    "weak": bool(counts.get("weak", False)),
                    "quotes": quotes,
                }
            )
        elif status == "rejected":
            rejected_appendix.append(
                {
                    "id": tid,
                    "title": str(theme["title"]),
                    "reason": rejection_notes.get(tid),
                }
            )

    return {
        "run_id": run_id,
        "generated_by": "deterministic_stub",
        "hypotheses": hypotheses,
        "approved_themes": approved_themes,
        "rejected_appendix": rejected_appendix,
    }


def _render_stub_markdown(payload: dict[str, Any]) -> str:
    lines = ["# VeriSynth Decision Brief", ""]
    lines.append("## Hypothesis Audit")
    for hyp in payload["hypotheses"]:
        lines.append(
            f"- **{hyp['text']}**: `{hyp['verdict']}` "
            f"(support={hyp['support']}, contradict={hyp['contradict']}, "
            f"soft={hyp['soft']}, mixed={hyp['mixed']}, total={hyp['total']})"
        )
    lines.extend(["", "## Approved Themes"])
    if not payload["approved_themes"]:
        lines.append("- No themes approved.")
    for theme in payload["approved_themes"]:
        pct = round(theme["share"] * 100)
        lines.append(
            f"### {theme['title']} ({theme['unique_participants']}/"
            f"{theme['total_interviewees']}, {pct}%)"
        )
        for q in theme["quotes"]:
            lines.append(f'- [{q["participant_id"]}] "{q["quote"]}"')
    lines.extend(["", "## Rejected by Founder"])
    if not payload["rejected_appendix"]:
        lines.append("- None")
    for rej in payload["rejected_appendix"]:
        reason = rej["reason"] or "No reason noted"
        lines.append(f"- {rej['title']} — {reason}")
    lines.append("")
    return "\n".join(lines)


@router.get("/runs/{run_id}/brief", dependencies=[Depends(rate_limit("read"))])
def get_brief(
    run_id: str,
    run: RunDep,
    conn: DbDep,
    format: Annotated[Literal["json", "md"], Query()] = "json",
) -> Any:
    """Serve locked decision brief (stub until T-024); strictly rejects unlocked runs."""
    if str(run["state"]) not in ("locked", "generating_brief", "complete") or not run.get(
        "locked_at"
    ):
        raise ApiDomainError(
            "NOT_LOCKED",
            "Review must be locked before viewing or exporting the decision brief.",
            status_code=409,
        )

    stored = repositories.get_brief(conn, run_id)
    if stored is not None:
        if format == "md":
            return Response(
                content=str(stored["markdown"]),
                media_type="text/markdown; charset=utf-8",
                headers={
                    "Content-Disposition": (
                        f'attachment; filename="verisynth-brief-{run_id[:8]}.md"'
                    )
                },
            )
        return json.loads(str(stored["json"]))

    payload = _build_stub_brief_payload(conn, run_id)
    if format == "md":
        return Response(
            content=_render_stub_markdown(payload),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="verisynth-brief-{run_id[:8]}.md"'
            },
        )
    return payload


@router.get("/runs/{run_id}/usage", dependencies=[Depends(rate_limit("read"))])
def get_usage(
    run_id: str,
    _run: RunDep,
    conn: DbDep,
) -> dict[str, Any]:
    """Return aggregated LLM calls and token counts per stage/provider/model."""
    rows = repositories.summarize_llm_usage(conn, run_id)
    totals = {
        "calls": sum(int(r["calls"]) for r in rows),
        "prompt_tokens": sum(int(r["prompt_tokens"] or 0) for r in rows),
        "completion_tokens": sum(int(r["completion_tokens"] or 0) for r in rows),
        "ok_calls": sum(int(r["ok_calls"] or 0) for r in rows),
    }
    return {"run_id": run_id, "usage": rows, "totals": totals}
