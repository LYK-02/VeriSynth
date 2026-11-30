"""Stage 6: Theme clustering over verified claims (no counts or verdicts from LLM)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.backend.db import repositories
from src.backend.db.connection import transaction
from src.backend.llm.router import ProviderRouter
from src.backend.llm.schemas import ClusterThemesResponse

CLUSTER_PROMPT_PATH = Path(__file__).resolve().parent.parent / "llm" / "prompts" / "cluster.md"
UNTHEMED_TITLE = "Unthemed"
UNTHEMED_DESCRIPTION = "Verified claims not grouped into another theme."


@dataclass(frozen=True)
class ClusterStageResult:
    """Summary counts for one execution of the clustering stage."""

    themes_created: int
    claims_assigned: int
    orphan_claims: int
    dropped_unknown_claim_ids: int
    duplicate_claim_assignments: int
    theme_counts: tuple[dict[str, Any], ...]


def load_cluster_prompt() -> str:
    """Read the versioned clustering system prompt from llm/prompts/cluster.md."""
    return CLUSTER_PROMPT_PATH.read_text(encoding="utf-8")


def build_cluster_claim_payload(
    verified_claims: Sequence[Mapping[str, Any]],
) -> list[dict[str, str]]:
    """Build strict minimal claim projection: (claim_id, type, summary, participant_id) ONLY."""
    return [
        {
            "claim_id": str(claim["id"]),
            "type": str(claim["claim_type"]),
            "summary": str(claim["summary"]),
            "participant_id": str(claim["participant_id"]),
        }
        for claim in verified_claims
    ]


def build_cluster_user_prompt(verified_claims: Sequence[Mapping[str, Any]]) -> str:
    """Serialize minimal verified-claim projection inside untrusted-data delimiters."""
    projection = build_cluster_claim_payload(verified_claims)
    serialized = json.dumps(projection, ensure_ascii=False, indent=2)
    return f"<<<BEGIN_VERIFIED_CLAIMS>>>\n{serialized}\n<<<END_VERIFIED_CLAIMS>>>"


def _normalize_theme_title(raw_title: str) -> str:
    title = " ".join(raw_title.split()).strip()[:80]
    if len(title) < 3:
        return "Untitled theme"
    return title


def _normalize_theme_description(raw_description: str) -> str:
    return " ".join(raw_description.split()).strip()[:400]


def run_cluster_stage(
    conn: sqlite3.Connection,
    router: ProviderRouter,
    run_id: str,
) -> ClusterStageResult:
    """Cluster verified ready-interview claims into proposed themes, then recount in SQL.

    Idempotently deletes existing themes for *run_id* before persisting new proposals.
    Drops unknown/hallucinated claim_ids, prevents assigning any claim to >1 theme,
    places unassigned verified claims into "Unthemed", and derives counts strictly in SQL.
    """
    verified_claims = repositories.list_verified_ready_claims(conn, run_id)

    if not verified_claims:
        with transaction(conn):
            repositories.delete_themes_for_run(conn, run_id)
            repositories.add_run_event(
                conn,
                run_id=run_id,
                stage="cluster",
                level="info",
                message="No verified claims to cluster; skipped theme generation.",
            )
        return ClusterStageResult(
            themes_created=0,
            claims_assigned=0,
            orphan_claims=0,
            dropped_unknown_claim_ids=0,
            duplicate_claim_assignments=0,
            theme_counts=(),
        )

    system_prompt = load_cluster_prompt()
    user_prompt = build_cluster_user_prompt(verified_claims)

    parsed, _meta = router.complete_json(
        "cluster", system_prompt, user_prompt, ClusterThemesResponse
    )

    valid_ids = {str(claim["id"]) for claim in verified_claims}
    assigned_ids: set[str] = set()
    dropped_unknown = 0
    duplicate_assignments = 0
    proposed_buckets: list[tuple[str, str, list[str]]] = []

    for item in parsed.themes:
        clean_claim_ids: list[str] = []
        for raw_cid in item.claim_ids:
            cid = str(raw_cid).strip()
            if cid not in valid_ids:
                dropped_unknown += 1
                continue
            if cid in assigned_ids:
                duplicate_assignments += 1
                continue
            assigned_ids.add(cid)
            clean_claim_ids.append(cid)

        if clean_claim_ids:
            proposed_buckets.append(
                (
                    _normalize_theme_title(item.title),
                    _normalize_theme_description(item.description),
                    clean_claim_ids,
                )
            )

    orphan_ids = [
        str(claim["id"]) for claim in verified_claims if str(claim["id"]) not in assigned_ids
    ]
    if orphan_ids:
        existing_unthemed_idx = next(
            (i for i, bucket in enumerate(proposed_buckets) if bucket[0].lower() == "unthemed"),
            None,
        )
        if existing_unthemed_idx is not None:
            title, desc, cids = proposed_buckets[existing_unthemed_idx]
            proposed_buckets[existing_unthemed_idx] = (title, desc, [*cids, *orphan_ids])
        else:
            proposed_buckets.append((UNTHEMED_TITLE, UNTHEMED_DESCRIPTION, orphan_ids))
        assigned_ids.update(orphan_ids)

    with transaction(conn):
        repositories.delete_themes_for_run(conn, run_id)

        for position, (title, description, claim_ids) in enumerate(proposed_buckets):
            theme_id = str(uuid.uuid4())
            repositories.create_theme(
                conn,
                theme_id=theme_id,
                run_id=run_id,
                title=title,
                description=description,
                status="proposed",
                origin="ai",
                position=position,
            )
            repositories.link_theme_claims(conn, run_id, theme_id, claim_ids)

        if dropped_unknown or duplicate_assignments:
            repositories.add_run_event(
                conn,
                run_id=run_id,
                stage="cluster",
                level="warning",
                message=(
                    f"Cluster validation cleaned {dropped_unknown} unknown claim_id(s) and "
                    f"{duplicate_assignments} duplicate assignment(s)."
                ),
            )

        recounted = repositories.count_theme_participants(conn, run_id)
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="cluster",
            level="info",
            message=(
                f"Clustered {len(assigned_ids)} verified claims into "
                f"{len(proposed_buckets)} themes ({len(orphan_ids)} unthemed)."
            ),
        )

    return ClusterStageResult(
        themes_created=len(proposed_buckets),
        claims_assigned=len(assigned_ids),
        orphan_claims=len(orphan_ids),
        dropped_unknown_claim_ids=dropped_unknown,
        duplicate_claim_assignments=duplicate_assignments,
        theme_counts=tuple(recounted),
    )
