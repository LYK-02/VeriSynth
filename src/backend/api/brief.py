"""Decision brief (T-024) and LLM usage endpoints."""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from src.backend.api.deps import ContainerDep, DbDep, RunDep, rate_limit
from src.backend.db import repositories
from src.backend.pipeline.brief import generate_and_save_brief, render_brief_markdown
from src.backend.pipeline.runner import PipelineStageError
from src.backend.security.validation import ApiDomainError

router = APIRouter(tags=["brief"])


@router.get("/runs/{run_id}/brief", dependencies=[Depends(rate_limit("read"))])
def get_brief(
    run_id: str,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
    format: Annotated[Literal["json", "md"], Query()] = "json",
) -> Any:
    """Generate (if locked without saved brief) and serve verified decision brief."""
    if str(run["state"]) not in ("locked", "generating_brief", "complete") or not run.get(
        "locked_at"
    ):
        raise ApiDomainError(
            "NOT_LOCKED",
            "Review must be locked before viewing or exporting the decision brief.",
            status_code=409,
        )

    stored = repositories.get_brief(conn, run_id)
    if stored is None:
        router_instance = container.create_router(conn, run_id)
        try:
            payload = generate_and_save_brief(conn, router_instance, run_id)
        except PipelineStageError as exc:
            status_code = 404 if exc.code == "RUN_NOT_FOUND" else 409
            raise ApiDomainError(exc.code, exc.message, status_code=status_code) from exc
        stored = repositories.get_brief(conn, run_id)
        markdown_text = (
            str(stored["markdown"]) if stored is not None else render_brief_markdown(payload)
        )
    else:
        payload = json.loads(str(stored["json"]))
        markdown_text = str(stored["markdown"])

    if format == "md":
        return Response(
            content=markdown_text,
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
