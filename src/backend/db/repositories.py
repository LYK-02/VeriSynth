"""SQLite repositories, SQL participant counting, and pure hypothesis verdict rules."""

from __future__ import annotations

import hashlib
import hmac
import json
import sqlite3
import uuid
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from src.backend.db.connection import transaction

WEAK_SIGNAL_THRESHOLD = 0.30
HYPOTHESIS_SUPPORTED_MIN_SUPPORT = 0.50
HYPOTHESIS_SUPPORTED_MAX_CONTRADICT = 0.20
HYPOTHESIS_CONTRADICTED_MIN_CONTRADICT = 0.30
HYPOTHESIS_INSUFFICIENT_MAX_DECISIVE = 0.30
ACTIVE_THEME_STATUSES = ("proposed", "approved")


class VersionConflictError(Exception):
    """Raised when optimistic locking expected_version does not match stored version."""


class RepositoryRuleError(Exception):
    """Raised when a domain invariant (UNDECIDED_THEMES, MERGE_INVALID, etc.) fails."""

    def __init__(self, code: str, message: str, *, status_code: int = 409) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(UTC).isoformat()


def hash_token(token: str) -> str:
    """Return SHA-256 hex digest of a raw run token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def verify_token(token: str, token_hash: str) -> bool:
    """Constant-time comparison between a raw token and stored SHA-256 hex digest."""
    return hmac.compare_digest(hash_token(token), token_hash)


def check_expected_version(actual_version: int, expected_version: int) -> None:
    """Raise VersionConflictError if actual_version differs from expected_version."""
    if actual_version != expected_version:
        raise VersionConflictError(f"Expected version {expected_version}, found {actual_version}.")


def compute_hypothesis_verdict(
    ready_count: int,
    claims: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Compute hypothesis verdict purely from verified claims of ready interviews.

    Per participant, take the strongest verified signal:
    - behavioral support (paid_signal or non-polite stance=='supports') -> support
    - polite_hypothetical -> soft (never counts as support)
    - stance=='contradicts' -> contradict
    - both support and contradict -> mixed (counted in neither support nor contradict)
    """
    per_participant: dict[str, set[str]] = {}
    for claim in claims:
        if int(claim.get("verified", 0)) != 1:
            continue
        pid = str(claim["participant_id"])
        ctype = str(claim.get("claim_type", ""))
        stance = claim.get("stance")
        signals = per_participant.setdefault(pid, set())
        if ctype == "polite_hypothetical":
            signals.add("soft")
            if stance == "contradicts":
                signals.add("contradict")
        elif stance == "contradicts":
            signals.add("contradict")
        elif ctype == "paid_signal" or stance == "supports":
            signals.add("support")

    support = 0
    contradict = 0
    soft = 0
    mixed = 0
    for signals in per_participant.values():
        has_support = "support" in signals
        has_contradict = "contradict" in signals
        if has_support and has_contradict:
            mixed += 1
        elif has_support:
            support += 1
        elif has_contradict:
            contradict += 1
        elif "soft" in signals:
            soft += 1

    if ready_count <= 0:
        verdict = "insufficient"
    elif (
        support / ready_count >= HYPOTHESIS_SUPPORTED_MIN_SUPPORT
        and contradict / ready_count < HYPOTHESIS_SUPPORTED_MAX_CONTRADICT
    ):
        verdict = "supported"
    elif (
        contradict / ready_count >= HYPOTHESIS_CONTRADICTED_MIN_CONTRADICT and contradict > support
    ):
        verdict = "contradicted"
    elif (support + contradict) / ready_count < HYPOTHESIS_INSUFFICIENT_MAX_DECISIVE:
        verdict = "insufficient"
    else:
        verdict = "mixed"

    return {
        "verdict": verdict,
        "support": support,
        "contradict": contradict,
        "soft": soft,
        "mixed": mixed,
        "total": ready_count,
    }


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def create_run(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    token_hash: str,
    hypotheses: Sequence[tuple[str, str]],
    consent_at: str | None,
    ttl_hours: int = 24,
    is_demo: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Insert a new run and 1-3 hypotheses atomically."""
    ts = now or datetime.now(UTC)
    created_at = ts.isoformat()
    expires_at = (ts + timedelta(hours=ttl_hours)).isoformat()
    with transaction(conn):
        conn.execute(
            """
            INSERT INTO runs (
                id, token_hash, state, is_demo, consent_at,
                created_at, updated_at, expires_at, version
            )
            VALUES (?, ?, 'created', ?, ?, ?, ?, ?, 1)
            """,
            (
                run_id,
                token_hash,
                1 if is_demo else 0,
                consent_at,
                created_at,
                created_at,
                expires_at,
            ),
        )
        for idx, (hyp_id, text) in enumerate(hypotheses, start=1):
            conn.execute(
                "INSERT INTO hypotheses (id, run_id, idx, text) VALUES (?, ?, ?, ?)",
                (hyp_id, run_id, idx, text),
            )
    run = get_run(conn, run_id)
    assert run is not None
    return run


def get_run(conn: sqlite3.Connection, run_id: str) -> dict[str, Any] | None:
    """Fetch a run row by id."""
    row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    return _row_to_dict(row)


def get_run_by_token(
    conn: sqlite3.Connection, run_id: str, raw_token: str
) -> dict[str, Any] | None:
    """Fetch run iff raw_token matches stored token_hash in constant time."""
    run = get_run(conn, run_id)
    if run is None or not verify_token(raw_token, run["token_hash"]):
        return None
    return run


def list_hypotheses(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    """Return hypotheses for a run ordered by idx."""
    rows = conn.execute(
        "SELECT * FROM hypotheses WHERE run_id = ? ORDER BY idx ASC",
        (run_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def update_run_state(
    conn: sqlite3.Connection,
    run_id: str,
    state: str,
    *,
    failed_stage: str | None = None,
    error_code: str | None = None,
    expected_version: int | None = None,
    locked_at: str | None = None,
) -> dict[str, Any]:
    """Update run state and bump version, checking expected_version if supplied."""
    run = get_run(conn, run_id)
    if run is None:
        raise ValueError(f"Run {run_id} not found")
    if expected_version is not None:
        check_expected_version(int(run["version"]), expected_version)
    now_iso = utc_now_iso()
    cur = conn.execute(
        """
        UPDATE runs
        SET state = ?, failed_stage = ?, error_code = ?,
            locked_at = COALESCE(?, locked_at),
            updated_at = ?, version = version + 1
        WHERE id = ? AND version = ?
        """,
        (state, failed_stage, error_code, locked_at, now_iso, run_id, run["version"]),
    )
    if cur.rowcount == 0:
        raise VersionConflictError(f"Run {run_id} version conflict during update.")
    updated = get_run(conn, run_id)
    assert updated is not None
    return updated


def delete_run(conn: sqlite3.Connection, run_id: str) -> bool:
    """Delete a run and cascade-delete all child rows."""
    cur = conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    return cur.rowcount > 0


def purge_expired_run_ids(conn: sqlite3.Connection, now_iso: str | None = None) -> list[str]:
    """Delete all runs whose expires_at is earlier than now_iso and return deleted IDs."""
    cutoff = now_iso or utc_now_iso()
    rows = conn.execute("SELECT id FROM runs WHERE expires_at < ?", (cutoff,)).fetchall()
    run_ids = [str(r["id"]) for r in rows]
    if run_ids:
        conn.execute("DELETE FROM runs WHERE expires_at < ?", (cutoff,))
    return run_ids


def purge_expired_runs(conn: sqlite3.Connection, now_iso: str | None = None) -> int:
    """Delete all runs whose expires_at is earlier than now_iso."""
    return len(purge_expired_run_ids(conn, now_iso=now_iso))


def add_interview(
    conn: sqlite3.Connection,
    *,
    interview_id: str,
    run_id: str,
    participant_id: str,
    source_type: str,
    original_name: str,
    scrubbed_text: str,
    word_count: int,
    status: str,
    audio_seconds: float | None = None,
) -> dict[str, Any]:
    """Insert an interview row for a run."""
    conn.execute(
        """
        INSERT INTO interviews (
            id, run_id, participant_id, source_type, original_name,
            scrubbed_text, word_count, audio_seconds, status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            interview_id,
            run_id,
            participant_id,
            source_type,
            original_name,
            scrubbed_text,
            word_count,
            audio_seconds,
            status,
        ),
    )
    row = conn.execute("SELECT * FROM interviews WHERE id = ?", (interview_id,)).fetchone()
    assert row is not None
    return dict(row)


def add_turns(
    conn: sqlite3.Connection,
    interview_id: str,
    turns: Sequence[Mapping[str, Any]],
) -> None:
    """Insert parsed speaker turns for an interview."""
    if not turns:
        return
    conn.executemany(
        """
        INSERT INTO turns (id, interview_id, idx, speaker, text, start_char, end_char)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                t["id"],
                interview_id,
                t["idx"],
                t["speaker"],
                t["text"],
                t["start_char"],
                t["end_char"],
            )
            for t in turns
        ],
    )


def update_interview_transcription(
    conn: sqlite3.Connection,
    interview_id: str,
    *,
    scrubbed_text: str,
    word_count: int,
    status: str,
    turns: Sequence[Mapping[str, Any]],
) -> None:
    """Persist scrubbed transcript, status, and parsed turns after audio transcription."""
    conn.execute(
        """
        UPDATE interviews
        SET scrubbed_text = ?, word_count = ?, status = ?
        WHERE id = ?
        """,
        (scrubbed_text, word_count, status, interview_id),
    )
    conn.execute("DELETE FROM turns WHERE interview_id = ?", (interview_id,))
    add_turns(conn, interview_id, turns)


def list_turns(conn: sqlite3.Connection, interview_id: str) -> list[dict[str, Any]]:
    """Return parsed turns for an interview ordered by idx."""
    rows = conn.execute(
        "SELECT * FROM turns WHERE interview_id = ? ORDER BY idx ASC",
        (interview_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def list_interviews(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    """Return interviews for a run ordered by participant_id."""
    rows = conn.execute(
        "SELECT * FROM interviews WHERE run_id = ? ORDER BY participant_id ASC",
        (run_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def count_ready_interviews(conn: sqlite3.Connection, run_id: str) -> int:
    """Return denominator count of interviews with status='ready'."""
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM interviews WHERE run_id = ? AND status = 'ready'",
        (run_id,),
    ).fetchone()
    return int(row["cnt"]) if row is not None else 0


def insert_claims(conn: sqlite3.Connection, claims: Sequence[Mapping[str, Any]]) -> None:
    """Insert extracted claims for a run."""
    conn.executemany(
        """
        INSERT INTO claims (
            id, run_id, interview_id, participant_id, claim_type, summary,
            quote, start_char, end_char, verified, verify_reason, hypothesis_id, stance
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                c["id"],
                c["run_id"],
                c["interview_id"],
                c["participant_id"],
                c["claim_type"],
                c["summary"],
                c["quote"],
                c.get("start_char"),
                c.get("end_char"),
                int(c.get("verified", 0)),
                c.get("verify_reason"),
                c.get("hypothesis_id"),
                c.get("stance"),
            )
            for c in claims
        ],
    )


def update_claim_verification(
    conn: sqlite3.Connection,
    claim_id: str,
    *,
    verified: int,
    verify_reason: str,
    start_char: int | None,
    end_char: int | None,
) -> None:
    """Persist verification result and character offsets for a claim."""
    conn.execute(
        """
        UPDATE claims
        SET verified = ?, verify_reason = ?, start_char = ?, end_char = ?
        WHERE id = ?
        """,
        (verified, verify_reason, start_char, end_char, claim_id),
    )


def list_claims(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    verified: int | None = None,
) -> list[dict[str, Any]]:
    """List claims for a run, optionally filtered by verified flag."""
    if verified is None:
        rows = conn.execute("SELECT * FROM claims WHERE run_id = ?", (run_id,)).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM claims WHERE run_id = ? AND verified = ?",
            (run_id, verified),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_claims_for_run(conn: sqlite3.Connection, run_id: str) -> int:
    """Delete all extracted claims for a run (used before idempotent extract rerun)."""
    cur = conn.execute("DELETE FROM claims WHERE run_id = ?", (run_id,))
    return cur.rowcount


def list_verified_ready_claims(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    """Return verified claims belonging to ready interviews for clustering and review."""
    rows = conn.execute(
        """
        SELECT c.*
        FROM claims c
        JOIN interviews i ON i.id = c.interview_id
        WHERE c.run_id = ? AND c.verified = 1 AND i.status = 'ready'
        ORDER BY c.participant_id ASC, c.start_char ASC, c.id ASC
        """,
        (run_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def count_claims_by_verification(conn: sqlite3.Connection, run_id: str) -> dict[str, int]:
    """Return exact counts of verified vs unverified claims for a run."""
    row = conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN verified = 1 THEN 1 ELSE 0 END), 0) AS verified,
            COALESCE(SUM(CASE WHEN verified = 0 THEN 1 ELSE 0 END), 0) AS unverified
        FROM claims
        WHERE run_id = ?
        """,
        (run_id,),
    ).fetchone()
    if row is None:
        return {"verified": 0, "unverified": 0}
    return {"verified": int(row["verified"]), "unverified": int(row["unverified"])}


def list_themes(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    """Return all themes for a run ordered by position and creation timestamp."""
    rows = conn.execute(
        "SELECT * FROM themes WHERE run_id = ? ORDER BY position ASC, created_at ASC",
        (run_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def delete_themes_for_run(conn: sqlite3.Connection, run_id: str) -> int:
    """Delete all themes (and cascading theme_claims) for a run before clustering rerun."""
    cur = conn.execute("DELETE FROM themes WHERE run_id = ?", (run_id,))
    return cur.rowcount


def create_theme(
    conn: sqlite3.Connection,
    *,
    theme_id: str,
    run_id: str,
    title: str,
    description: str = "",
    status: str = "proposed",
    origin: str = "ai",
    position: int = 0,
    merged_into: str | None = None,
) -> dict[str, Any]:
    """Create a theme row."""
    now_iso = utc_now_iso()
    conn.execute(
        """
        INSERT INTO themes (
            id, run_id, title, description, status, merged_into,
            origin, position, created_at, updated_at, version
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            theme_id,
            run_id,
            title,
            description,
            status,
            merged_into,
            origin,
            position,
            now_iso,
            now_iso,
        ),
    )
    row = conn.execute("SELECT * FROM themes WHERE id = ?", (theme_id,)).fetchone()
    assert row is not None
    return dict(row)


def link_theme_claims(
    conn: sqlite3.Connection,
    run_id: str,
    theme_id: str,
    claim_ids: Sequence[str],
) -> None:
    """Link claims to a theme while enforcing one active theme per claim."""
    for claim_id in claim_ids:
        existing = conn.execute(
            """
            SELECT tc.theme_id
            FROM theme_claims tc
            JOIN themes t ON t.id = tc.theme_id
            WHERE tc.claim_id = ? AND t.run_id = ?
              AND t.status IN ('proposed', 'approved') AND tc.theme_id != ?
            """,
            (claim_id, run_id, theme_id),
        ).fetchone()
        if existing is not None:
            raise ValueError(
                f"Claim {claim_id} already belongs to active theme {existing['theme_id']}"
            )
        conn.execute(
            "INSERT OR IGNORE INTO theme_claims (theme_id, claim_id) VALUES (?, ?)",
            (theme_id, claim_id),
        )


def update_theme_with_version(
    conn: sqlite3.Connection,
    theme_id: str,
    *,
    expected_version: int,
    status: str | None = None,
    title: str | None = None,
    merged_into: str | None = None,
) -> dict[str, Any]:
    """Atomically update a theme if expected_version matches, bumping version."""
    row = conn.execute("SELECT * FROM themes WHERE id = ?", (theme_id,)).fetchone()
    if row is None:
        raise ValueError(f"Theme {theme_id} not found")
    check_expected_version(int(row["version"]), expected_version)
    now_iso = utc_now_iso()
    cur = conn.execute(
        """
        UPDATE themes
        SET status = COALESCE(?, status),
            title = COALESCE(?, title),
            merged_into = COALESCE(?, merged_into),
            updated_at = ?,
            version = version + 1
        WHERE id = ? AND version = ?
        """,
        (status, title, merged_into, now_iso, theme_id, expected_version),
    )
    if cur.rowcount == 0:
        raise VersionConflictError(f"Theme {theme_id} modified concurrently.")
    updated = conn.execute("SELECT * FROM themes WHERE id = ?", (theme_id,)).fetchone()
    assert updated is not None
    return dict(updated)


def count_theme_participants(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    weak_threshold: float = WEAK_SIGNAL_THRESHOLD,
) -> list[dict[str, Any]]:
    """Count unique verified participants per active theme in SQL and compute share/weak flag."""
    ready_total = count_ready_interviews(conn, run_id)
    rows = conn.execute(
        """
        SELECT t.id AS theme_id,
               t.title AS title,
               t.status AS status,
               t.version AS version,
               t.position AS position,
               COUNT(DISTINCT CASE
                   WHEN c.verified = 1 AND i.status = 'ready' THEN c.participant_id
               END) AS unique_participants
        FROM themes t
        LEFT JOIN theme_claims tc ON tc.theme_id = t.id
        LEFT JOIN claims c ON c.id = tc.claim_id
        LEFT JOIN interviews i ON i.id = c.interview_id
        WHERE t.run_id = ? AND t.status IN ('proposed', 'approved')
        GROUP BY t.id
        ORDER BY t.position ASC, t.created_at ASC
        """,
        (run_id,),
    ).fetchall()
    results: list[dict[str, Any]] = []
    for row in rows:
        unique_cnt = int(row["unique_participants"])
        share = round(unique_cnt / ready_total, 4) if ready_total > 0 else 0.0
        results.append(
            {
                "theme_id": row["theme_id"],
                "title": row["title"],
                "status": row["status"],
                "version": int(row["version"]),
                "unique_participants": unique_cnt,
                "total_interviewees": ready_total,
                "share": share,
                "weak": share < weak_threshold,
            }
        )
    return results


def audit_hypotheses(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    """Compute hypothesis audit verdicts for a run using SQL-fetched verified claims."""
    ready_total = count_ready_interviews(conn, run_id)
    hyps = list_hypotheses(conn, run_id)
    results: list[dict[str, Any]] = []
    for hyp in hyps:
        rows = conn.execute(
            """
            SELECT c.participant_id, c.claim_type, c.stance, c.verified
            FROM claims c
            JOIN interviews i ON i.id = c.interview_id
            WHERE c.run_id = ? AND c.hypothesis_id = ?
              AND c.verified = 1 AND i.status = 'ready'
            """,
            (run_id, hyp["id"]),
        ).fetchall()
        verdict = compute_hypothesis_verdict(ready_total, [dict(r) for r in rows])
        results.append(
            {"hypothesis_id": hyp["id"], "idx": hyp["idx"], "text": hyp["text"], **verdict}
        )
    return results


def append_decision(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    action: str,
    before_obj: Mapping[str, Any],
    after_obj: Mapping[str, Any],
    theme_id: str | None = None,
    note: str | None = None,
) -> int:
    """Append an immutable decision row to the audit log."""
    cur = conn.execute(
        """
        INSERT INTO decisions (run_id, theme_id, action, before_json, after_json, note, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id,
            theme_id,
            action,
            json.dumps(dict(before_obj)),
            json.dumps(dict(after_obj)),
            note,
            utc_now_iso(),
        ),
    )
    assert cur.lastrowid is not None
    return int(cur.lastrowid)


def list_decisions(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """List append-only audit decisions ordered by id."""
    rows = conn.execute(
        "SELECT * FROM decisions WHERE run_id = ? ORDER BY id ASC LIMIT ? OFFSET ?",
        (run_id, limit, offset),
    ).fetchall()
    return [dict(r) for r in rows]


def add_run_event(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    stage: str,
    level: str,
    message: str,
    provider: str | None = None,
) -> int:
    """Record a diagnostic run event (no transcript text or secrets)."""
    cur = conn.execute(
        """
        INSERT INTO run_events (run_id, stage, level, message, provider, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (run_id, stage, level, message, provider, utc_now_iso()),
    )
    assert cur.lastrowid is not None
    return int(cur.lastrowid)


def list_run_events(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Return latest run_events ordered chronologically."""
    rows = conn.execute(
        """
        SELECT * FROM (
            SELECT * FROM run_events WHERE run_id = ? ORDER BY id DESC LIMIT ?
        ) ORDER BY id ASC
        """,
        (run_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def get_latest_run_provider(conn: sqlite3.Connection, run_id: str) -> str | None:
    """Return the latest non-empty provider recorded for this run beyond the 20-event window."""
    row = conn.execute(
        """
        SELECT provider FROM run_events
        WHERE run_id = ? AND provider IS NOT NULL AND provider != ''
        ORDER BY id DESC LIMIT 1
        """,
        (run_id,),
    ).fetchone()
    if row is not None and row["provider"]:
        return str(row["provider"])
    usage_row = conn.execute(
        """
        SELECT provider FROM llm_usage
        WHERE run_id = ? AND provider IS NOT NULL AND provider != ''
        ORDER BY id DESC LIMIT 1
        """,
        (run_id,),
    ).fetchone()
    if usage_row is not None and usage_row["provider"]:
        return str(usage_row["provider"])
    return None


def add_llm_usage(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    stage: str,
    provider: str,
    model: str,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    ok: bool = True,
    latency_ms: int = 0,
) -> int:
    """Record per-call LLM token/latency metrics for AI Disclosure."""
    cur = conn.execute(
        """
        INSERT INTO llm_usage (
            run_id, stage, provider, model, prompt_tokens,
            completion_tokens, ok, latency_ms, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id,
            stage,
            provider,
            model,
            prompt_tokens,
            completion_tokens,
            1 if ok else 0,
            latency_ms,
            utc_now_iso(),
        ),
    )
    assert cur.lastrowid is not None
    return int(cur.lastrowid)


def summarize_llm_usage(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    """Aggregate LLM calls and tokens per stage/provider/model for a run."""
    rows = conn.execute(
        """
        SELECT stage, provider, model,
               COUNT(*) AS calls,
               SUM(prompt_tokens) AS prompt_tokens,
               SUM(completion_tokens) AS completion_tokens,
               SUM(CASE WHEN ok = 1 THEN 1 ELSE 0 END) AS ok_calls
        FROM llm_usage
        WHERE run_id = ?
        GROUP BY stage, provider, model
        ORDER BY stage ASC, provider ASC
        """,
        (run_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_interview(
    conn: sqlite3.Connection,
    run_id: str,
    interview_id: str,
) -> dict[str, Any] | None:
    """Fetch a single interview scoped to run_id."""
    row = conn.execute(
        "SELECT * FROM interviews WHERE id = ? AND run_id = ?",
        (interview_id, run_id),
    ).fetchone()
    return _row_to_dict(row)


def delete_interview(conn: sqlite3.Connection, run_id: str, interview_id: str) -> bool:
    """Delete a single interview (cascading turns) before run start."""
    cur = conn.execute(
        "DELETE FROM interviews WHERE id = ? AND run_id = ?",
        (interview_id, run_id),
    )
    return cur.rowcount > 0


def get_theme(conn: sqlite3.Connection, run_id: str, theme_id: str) -> dict[str, Any] | None:
    """Fetch a single theme scoped to run_id."""
    row = conn.execute(
        "SELECT * FROM themes WHERE id = ? AND run_id = ?",
        (theme_id, run_id),
    ).fetchone()
    return _row_to_dict(row)


def list_claims_for_active_themes(
    conn: sqlite3.Connection,
    run_id: str,
) -> dict[str, list[dict[str, Any]]]:
    """Return verified ready claims grouped by active theme_id with scrubbed context source."""
    rows = conn.execute(
        """
        SELECT tc.theme_id AS theme_id,
               c.id AS id,
               c.participant_id AS participant_id,
               c.claim_type AS claim_type,
               c.summary AS summary,
               c.quote AS quote,
               c.start_char AS start_char,
               c.end_char AS end_char,
               c.hypothesis_id AS hypothesis_id,
               c.stance AS stance,
               i.scrubbed_text AS scrubbed_text
        FROM theme_claims tc
        JOIN themes t ON t.id = tc.theme_id
        JOIN claims c ON c.id = tc.claim_id
        JOIN interviews i ON i.id = c.interview_id
        WHERE t.run_id = ? AND t.status IN ('proposed', 'approved')
          AND c.verified = 1 AND i.status = 'ready'
        ORDER BY c.participant_id ASC, c.start_char ASC, c.id ASC
        """,
        (run_id,),
    ).fetchall()
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["theme_id"]), []).append(dict(row))
    return grouped


def list_unverified_claims(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    """Return unverified claims for the Review Gate Unverified tray."""
    rows = conn.execute(
        """
        SELECT id, participant_id, claim_type, summary, quote, verify_reason
        FROM claims
        WHERE run_id = ? AND verified = 0
        ORDER BY participant_id ASC, id ASC
        """,
        (run_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def count_decisions(conn: sqlite3.Connection, run_id: str) -> int:
    """Return total append-only decisions recorded for a run."""
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM decisions WHERE run_id = ?",
        (run_id,),
    ).fetchone()
    return int(row["cnt"]) if row is not None else 0


def get_brief(conn: sqlite3.Connection, run_id: str) -> dict[str, Any] | None:
    """Fetch persisted decision brief row if generated."""
    row = conn.execute("SELECT * FROM briefs WHERE run_id = ?", (run_id,)).fetchone()
    return _row_to_dict(row)


def save_brief(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    markdown: str,
    json_text: str,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Persist generated decision brief Markdown and JSON payload for a run."""
    ts = generated_at or utc_now_iso()
    conn.execute(
        """
        INSERT INTO briefs (run_id, markdown, json, generated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(run_id) DO UPDATE SET
            markdown = excluded.markdown,
            json = excluded.json,
            generated_at = excluded.generated_at
        """,
        (run_id, markdown, json_text, ts),
    )
    row = get_brief(conn, run_id)
    assert row is not None
    return row


def list_rejection_reasons(conn: sqlite3.Connection, run_id: str) -> dict[str, str | None]:
    """Return latest founder rejection note per theme_id from append-only decisions."""
    rows = conn.execute(
        """
        SELECT theme_id, note
        FROM decisions
        WHERE run_id = ? AND action = 'reject' AND theme_id IS NOT NULL
        ORDER BY id ASC
        """,
        (run_id,),
    ).fetchall()
    reasons: dict[str, str | None] = {}
    for row in rows:
        reasons[str(row["theme_id"])] = row["note"]
    return reasons


def list_unlabeled_ready_participants(conn: sqlite3.Connection, run_id: str) -> list[str]:
    """Return participant IDs of ready interviews whose parsed turns are all unlabeled."""
    rows = conn.execute(
        """
        SELECT i.participant_id
        FROM interviews i
        JOIN turns t ON t.interview_id = i.id
        WHERE i.run_id = ? AND i.status = 'ready'
        GROUP BY i.id, i.participant_id
        HAVING SUM(CASE WHEN t.speaker != 'unknown' THEN 1 ELSE 0 END) = 0
        ORDER BY i.participant_id ASC
        """,
        (run_id,),
    ).fetchall()
    return [str(r["participant_id"]) for r in rows]


def record_retry_decision(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    failed_stage: str | None,
) -> int:
    """Append an immutable audit row recording a human pipeline retry."""
    return append_decision(
        conn,
        run_id=run_id,
        action="retry_stage",
        before_obj={"state": "failed_retryable", "failed_stage": failed_stage},
        after_obj={"state": "retrying", "resume_stage": failed_stage},
    )


def decide_theme_atomic(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    theme_id: str,
    action: str,
    expected_version: int,
    note: str | None = None,
) -> dict[str, Any]:
    """Apply approve/reject/undo decision and append audit row in one transaction."""
    status_map = {
        "approve": "approved",
        "reject": "rejected",
        "undo": "proposed",
        "propose": "proposed",
    }
    target_status = status_map[action]
    audit_action = "undo" if target_status == "proposed" else action

    with transaction(conn):
        row = get_theme(conn, run_id, theme_id)
        if row is None:
            raise RepositoryRuleError(
                "THEME_NOT_ACTIVE", "Theme not found in this run.", status_code=409
            )
        old_status = str(row["status"])
        if old_status in ("merged", "split"):
            raise RepositoryRuleError(
                "THEME_NOT_ACTIVE",
                f"Theme cannot be modified from '{old_status}'.",
                status_code=409,
            )
        if action in ("approve", "reject") and old_status not in ACTIVE_THEME_STATUSES:
            raise RepositoryRuleError(
                "THEME_NOT_ACTIVE", f"Theme is '{old_status}' and not active.", status_code=409
            )

        updated = update_theme_with_version(
            conn,
            theme_id,
            expected_version=expected_version,
            status=target_status,
        )
        append_decision(
            conn,
            run_id=run_id,
            theme_id=theme_id,
            action=audit_action,
            before_obj={"status": old_status, "version": int(row["version"])},
            after_obj={
                "status": target_status,
                "version": int(updated["version"]),
                **({"compensating": True} if target_status == "proposed" else {}),
            },
            note=note,
        )
        return updated


def rename_theme_atomic(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    theme_id: str,
    new_title: str,
    expected_version: int,
    note: str | None = None,
) -> dict[str, Any]:
    """Rename an active theme with version check and append an audit decision atomically."""
    with transaction(conn):
        row = get_theme(conn, run_id, theme_id)
        if row is None or str(row["status"]) not in ACTIVE_THEME_STATUSES:
            raise RepositoryRuleError(
                "THEME_NOT_ACTIVE", "Theme is missing or not active.", status_code=409
            )
        old_title = str(row["title"])
        updated = update_theme_with_version(
            conn,
            theme_id,
            expected_version=expected_version,
            title=new_title,
        )
        append_decision(
            conn,
            run_id=run_id,
            theme_id=theme_id,
            action="rename",
            before_obj={"title": old_title, "version": int(row["version"])},
            after_obj={"title": new_title, "version": int(updated["version"])},
            note=note,
        )
        return updated


def merge_themes_atomic(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    theme_ids: Sequence[str],
    new_title: str,
    expected_versions: Mapping[str, int],
    note: str | None = None,
) -> dict[str, Any]:
    """Merge >=2 distinct active themes and insert one audit row in one transaction."""
    unique_ids: list[str] = []
    for tid in theme_ids:
        if tid in unique_ids:
            raise RepositoryRuleError(
                "MERGE_INVALID", "Duplicate theme_id in merge request.", status_code=422
            )
        unique_ids.append(tid)
    if len(unique_ids) < 2:
        raise RepositoryRuleError(
            "MERGE_INVALID", "Merge requires at least 2 distinct active themes.", status_code=422
        )

    with transaction(conn):
        sources: list[dict[str, Any]] = []
        for tid in unique_ids:
            row = get_theme(conn, run_id, tid)
            if row is None:
                raise RepositoryRuleError(
                    "MERGE_INVALID", f"Theme '{tid}' not found in run.", status_code=422
                )
            if str(row["status"]) not in ACTIVE_THEME_STATUSES:
                raise RepositoryRuleError(
                    "THEME_NOT_ACTIVE",
                    f"Theme '{tid}' is '{row['status']}' and cannot be merged.",
                    status_code=409,
                )
            sources.append(row)

        for src in sources:
            tid = str(src["id"])
            if tid not in expected_versions:
                raise RepositoryRuleError(
                    "VALIDATION_ERROR",
                    f"Missing expected_version for theme '{tid}'.",
                    status_code=422,
                )
            check_expected_version(int(src["version"]), int(expected_versions[tid]))

        placeholders = ",".join("?" for _ in unique_ids)
        claim_rows = conn.execute(
            f"SELECT DISTINCT claim_id FROM theme_claims WHERE theme_id IN ({placeholders})",
            tuple(unique_ids),
        ).fetchall()
        merged_claim_ids = [str(r["claim_id"]) for r in claim_rows]

        new_theme_id = str(uuid.uuid4())
        new_theme = create_theme(
            conn,
            theme_id=new_theme_id,
            run_id=run_id,
            title=new_title,
            description="",
            status="proposed",
            origin="human_merge",
            position=min(int(s["position"]) for s in sources),
        )
        for src in sources:
            tid = str(src["id"])
            update_theme_with_version(
                conn,
                tid,
                expected_version=int(expected_versions[tid]),
                status="merged",
                merged_into=new_theme_id,
            )
        link_theme_claims(conn, run_id, new_theme_id, merged_claim_ids)

        append_decision(
            conn,
            run_id=run_id,
            theme_id=new_theme_id,
            action="merge",
            before_obj={
                "sources": [
                    {
                        "id": str(s["id"]),
                        "title": str(s["title"]),
                        "status": str(s["status"]),
                        "version": int(s["version"]),
                    }
                    for s in sources
                ]
            },
            after_obj={
                "merged_theme_id": new_theme_id,
                "title": new_title,
                "status": "proposed",
                "claim_ids": merged_claim_ids,
            },
            note=note,
        )
        return new_theme


def split_theme_atomic(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    theme_id: str,
    groups: Sequence[tuple[str, Sequence[str]]],
    expected_version: int,
    note: str | None = None,
) -> list[dict[str, Any]]:
    """Split an active theme into >=2 disjoint claim groups in one transaction."""
    if len(groups) < 2:
        raise RepositoryRuleError(
            "SPLIT_INVALID", "Split requires at least 2 groups.", status_code=422
        )

    grouped_seen: set[str] = set()
    clean_groups: list[tuple[str, list[str]]] = []
    for title, claim_ids in groups:
        if not claim_ids:
            raise RepositoryRuleError(
                "SPLIT_INVALID", "Each split group must include at least 1 claim.", status_code=422
            )
        deduped: list[str] = []
        for cid in claim_ids:
            if cid in grouped_seen:
                raise RepositoryRuleError(
                    "SPLIT_INVALID",
                    f"Claim '{cid}' cannot appear in multiple split groups.",
                    status_code=422,
                )
            grouped_seen.add(cid)
            deduped.append(cid)
        clean_groups.append((title, deduped))

    with transaction(conn):
        source = get_theme(conn, run_id, theme_id)
        if source is None or str(source["status"]) not in ACTIVE_THEME_STATUSES:
            raise RepositoryRuleError(
                "THEME_NOT_ACTIVE", "Theme is missing or not active.", status_code=409
            )
        check_expected_version(int(source["version"]), expected_version)

        existing_rows = conn.execute(
            "SELECT claim_id FROM theme_claims WHERE theme_id = ?",
            (theme_id,),
        ).fetchall()
        existing_ids = [str(r["claim_id"]) for r in existing_rows]
        existing_set = set(existing_ids)

        if not grouped_seen.issubset(existing_set):
            raise RepositoryRuleError(
                "SPLIT_INVALID",
                "Split groups may only reference claims belonging to the target theme.",
                status_code=422,
            )

        update_theme_with_version(
            conn,
            theme_id,
            expected_version=expected_version,
            status="split",
        )

        leftovers = [cid for cid in existing_ids if cid not in grouped_seen]
        if leftovers:
            clean_groups.append(("Unthemed", leftovers))

        base_pos = int(source["position"])
        created_themes: list[dict[str, Any]] = []
        for offset, (title, cids) in enumerate(clean_groups):
            new_id = str(uuid.uuid4())
            created = create_theme(
                conn,
                theme_id=new_id,
                run_id=run_id,
                title=title,
                description="",
                status="proposed",
                origin="human_split",
                position=base_pos + offset,
            )
            link_theme_claims(conn, run_id, new_id, cids)
            created_themes.append(created)

        append_decision(
            conn,
            run_id=run_id,
            theme_id=theme_id,
            action="split",
            before_obj={
                "theme_id": theme_id,
                "title": str(source["title"]),
                "status": str(source["status"]),
                "claim_ids": existing_ids,
            },
            after_obj={
                "new_themes": [{"theme_id": t["id"], "title": t["title"]} for t in created_themes]
            },
            note=note,
        )
        return created_themes


def lock_run_atomic(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    note: str | None = None,
    expected_version: int | None = None,
) -> dict[str, Any]:
    """Server-enforced Review Gate: lock review iff zero themes remain proposed."""
    with transaction(conn):
        run = get_run(conn, run_id)
        if run is None:
            raise RepositoryRuleError("RUN_NOT_FOUND", "Run not found.", status_code=404)
        state = str(run["state"])
        if state in ("locked", "generating_brief", "complete"):
            raise RepositoryRuleError(
                "ALREADY_STARTED", "Review is already locked.", status_code=409
            )
        if state != "awaiting_review":
            raise RepositoryRuleError(
                "NOT_READY",
                "Run must finish processing before locking review.",
                status_code=409,
            )

        undecided_row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM themes WHERE run_id = ? AND status = 'proposed'",
            (run_id,),
        ).fetchone()
        undecided = int(undecided_row["cnt"]) if undecided_row is not None else 0
        if undecided > 0:
            raise RepositoryRuleError(
                "UNDECIDED_THEMES",
                f"{undecided} theme(s) remain undecided; approve or reject all themes first.",
                status_code=409,
            )

        updated = update_run_state(
            conn,
            run_id,
            "locked",
            locked_at=utc_now_iso(),
            expected_version=expected_version,
        )
        append_decision(
            conn,
            run_id=run_id,
            action="lock",
            before_obj={"state": "awaiting_review", "version": int(run["version"])},
            after_obj={
                "state": "locked",
                "locked_at": updated["locked_at"],
                "version": int(updated["version"]),
            },
            note=note,
        )
        return updated
