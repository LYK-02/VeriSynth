"""Stage 7: Deterministic theme recount and hypothesis audit (code & SQL only)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any

from src.backend.db import repositories
from src.backend.db.connection import transaction


@dataclass(frozen=True)
class AuditStageResult:
    """Derived theme participant counts and rule-based hypothesis verdicts."""

    ready_interviews: int
    verified_claims: int
    unverified_claims: int
    themes: tuple[dict[str, Any], ...]
    hypotheses: tuple[dict[str, Any], ...]


def run_audit_stage(conn: sqlite3.Connection, run_id: str) -> AuditStageResult:
    """Recompute SQL theme participant counts and deterministic hypothesis verdicts."""
    ready_interviews = repositories.count_ready_interviews(conn, run_id)
    claim_counts = repositories.count_claims_by_verification(conn, run_id)
    theme_counts = repositories.count_theme_participants(conn, run_id)
    hypothesis_audits = repositories.audit_hypotheses(conn, run_id)

    with transaction(conn):
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="recount",
            level="info",
            message=(
                f"Recount complete: {len(theme_counts)} active theme(s), "
                f"{len(hypothesis_audits)} hypothesis audit(s), "
                f"{claim_counts['verified']} verified / "
                f"{claim_counts['unverified']} unverified claims."
            ),
        )

    return AuditStageResult(
        ready_interviews=ready_interviews,
        verified_claims=claim_counts["verified"],
        unverified_claims=claim_counts["unverified"],
        themes=tuple(theme_counts),
        hypotheses=tuple(hypothesis_audits),
    )
