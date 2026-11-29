"""Tests for SQLite schema, connection pragmas, repositories, counting, and verdict rules."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db, transaction
from src.backend.db.repositories import VersionConflictError, compute_hypothesis_verdict


@pytest.fixture()
def db_conn(tmp_path: Path):
    db_file = tmp_path / "test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        yield conn
    finally:
        conn.close()


def _seed_run_with_interviews(
    conn,
    *,
    run_id: str = "run-1",
    ready_count: int = 4,
    include_too_short: bool = False,
) -> tuple[str, list[str]]:
    raw_token = "secret-run-token-123"
    repositories.create_run(
        conn,
        run_id=run_id,
        token_hash=repositories.hash_token(raw_token),
        hypotheses=[("hyp-1", "Founders waste hours manually reconciling invoices.")],
        consent_at="2026-11-29T12:00:00+00:00",
    )
    interview_ids: list[str] = []
    for idx in range(1, ready_count + 1):
        iid = f"int-{idx}"
        pid = f"P{idx:02d}"
        repositories.add_interview(
            conn,
            interview_id=iid,
            run_id=run_id,
            participant_id=pid,
            source_type="text",
            original_name=f"{pid}.txt",
            scrubbed_text="Participant: We hate manual invoice reconciliation every Friday.",
            word_count=200,
            status="ready",
        )
        interview_ids.append(iid)
    if include_too_short:
        repositories.add_interview(
            conn,
            interview_id="int-short",
            run_id=run_id,
            participant_id="P99",
            source_type="text",
            original_name="short.txt",
            scrubbed_text="Participant: Looks neat.",
            word_count=3,
            status="too_short",
        )
    return raw_token, interview_ids


def test_connection_pragmas(db_conn) -> None:
    fk = db_conn.execute("PRAGMA foreign_keys;").fetchone()[0]
    mode = db_conn.execute("PRAGMA journal_mode;").fetchone()[0]
    timeout = db_conn.execute("PRAGMA busy_timeout;").fetchone()[0]
    assert fk == 1
    assert str(mode).lower() == "wal"
    assert timeout == 5000


def test_token_lookup_constant_time(db_conn) -> None:
    raw_token, _ = _seed_run_with_interviews(db_conn, ready_count=1)
    assert repositories.get_run_by_token(db_conn, "run-1", raw_token) is not None
    assert repositories.get_run_by_token(db_conn, "run-1", "wrong-token") is None
    assert repositories.get_run_by_token(db_conn, "missing", raw_token) is None


def test_distinct_participant_counting_and_weak_flag(db_conn) -> None:
    _, interview_ids = _seed_run_with_interviews(db_conn, ready_count=4, include_too_short=True)
    # P01 repeats same pain 3 times -> must count ONCE.
    # P02 has an unverified claim -> must NOT count.
    # P99 is too_short -> excluded from denominator (4 ready) and not counted.
    claims = [
        {
            "id": "c1",
            "run_id": "run-1",
            "interview_id": interview_ids[0],
            "participant_id": "P01",
            "claim_type": "pain",
            "summary": "Manual entry is slow",
            "quote": "We hate manual invoice reconciliation every Friday.",
            "verified": 1,
            "verify_reason": "ok",
        },
        {
            "id": "c2",
            "run_id": "run-1",
            "interview_id": interview_ids[0],
            "participant_id": "P01",
            "claim_type": "pain",
            "summary": "Still slow",
            "quote": "We hate manual invoice reconciliation every Friday.",
            "verified": 1,
            "verify_reason": "ok",
        },
        {
            "id": "c3",
            "run_id": "run-1",
            "interview_id": interview_ids[0],
            "participant_id": "P01",
            "claim_type": "pain",
            "summary": "Repeated third time",
            "quote": "We hate manual invoice reconciliation every Friday.",
            "verified": 1,
            "verify_reason": "ok",
        },
        {
            "id": "c4",
            "run_id": "run-1",
            "interview_id": interview_ids[1],
            "participant_id": "P02",
            "claim_type": "pain",
            "summary": "Paraphrased",
            "quote": "Not exact substring",
            "verified": 0,
            "verify_reason": "not_found",
        },
    ]
    repositories.insert_claims(db_conn, claims)
    repositories.create_theme(db_conn, theme_id="t-weak", run_id="run-1", title="Manual work")
    repositories.link_theme_claims(db_conn, "run-1", "t-weak", ["c1", "c2", "c3", "c4"])

    counts = repositories.count_theme_participants(db_conn, "run-1")
    assert len(counts) == 1
    assert counts[0]["unique_participants"] == 1
    assert counts[0]["total_interviewees"] == 4
    assert counts[0]["share"] == 0.25
    assert counts[0]["weak"] is True

    # Add verified claim from P03 into a second active theme -> 2/4 = 0.50 (not weak)
    repositories.insert_claims(
        db_conn,
        [
            {
                "id": "c5",
                "run_id": "run-1",
                "interview_id": interview_ids[2],
                "participant_id": "P03",
                "claim_type": "pain",
                "summary": "Export pain",
                "quote": "We hate manual invoice reconciliation every Friday.",
                "verified": 1,
                "verify_reason": "ok",
            },
            {
                "id": "c6",
                "run_id": "run-1",
                "interview_id": interview_ids[3],
                "participant_id": "P04",
                "claim_type": "pain",
                "summary": "Export pain 2",
                "quote": "We hate manual invoice reconciliation every Friday.",
                "verified": 1,
                "verify_reason": "ok",
            },
        ],
    )
    repositories.create_theme(
        db_conn, theme_id="t-strong", run_id="run-1", title="Strong theme", position=1
    )
    repositories.link_theme_claims(db_conn, "run-1", "t-strong", ["c5", "c6"])
    counts2 = repositories.count_theme_participants(db_conn, "run-1")
    assert counts2[1]["unique_participants"] == 2
    assert counts2[1]["share"] == 0.5
    assert counts2[1]["weak"] is False


def test_compute_hypothesis_verdict_rules() -> None:
    # Polite hypothetical NEVER counts as support, even when stance='supports'
    polite_only = [
        {
            "participant_id": f"P{i:02d}",
            "claim_type": "polite_hypothetical",
            "stance": "supports",
            "verified": 1,
        }
        for i in range(1, 7)
    ]
    res_polite = compute_hypothesis_verdict(6, polite_only)
    assert res_polite == {
        "verdict": "insufficient",
        "support": 0,
        "contradict": 0,
        "soft": 6,
        "mixed": 0,
        "total": 6,
    }

    # Supported: >= 50% support and < 20% contradict
    supported_claims = [
        {"participant_id": "P01", "claim_type": "paid_signal", "stance": "supports", "verified": 1},
        {"participant_id": "P02", "claim_type": "pain", "stance": "supports", "verified": 1},
        {"participant_id": "P03", "claim_type": "pain", "stance": "supports", "verified": 1},
        {
            "participant_id": "P04",
            "claim_type": "polite_hypothetical",
            "stance": "supports",
            "verified": 1,
        },
    ]
    assert compute_hypothesis_verdict(6, supported_claims)["verdict"] == "supported"

    # Contradicted: >= 30% contradict and C > S
    contradicted_claims = [
        {
            "participant_id": "P01",
            "claim_type": "objection",
            "stance": "contradicts",
            "verified": 1,
        },
        {
            "participant_id": "P02",
            "claim_type": "objection",
            "stance": "contradicts",
            "verified": 1,
        },
        {"participant_id": "P03", "claim_type": "pain", "stance": "supports", "verified": 1},
    ]
    assert compute_hypothesis_verdict(5, contradicted_claims)["verdict"] == "contradicted"

    # Mixed bucket for a single participant with both support and contradict
    mixed_participant = [
        {"participant_id": "P01", "claim_type": "paid_signal", "stance": "supports", "verified": 1},
        {
            "participant_id": "P01",
            "claim_type": "objection",
            "stance": "contradicts",
            "verified": 1,
        },
        {"participant_id": "P02", "claim_type": "pain", "stance": "supports", "verified": 1},
        {
            "participant_id": "P03",
            "claim_type": "objection",
            "stance": "contradicts",
            "verified": 1,
        },
    ]
    res_mixed = compute_hypothesis_verdict(5, mixed_participant)
    assert res_mixed["mixed"] == 1
    assert res_mixed["support"] == 1
    assert res_mixed["contradict"] == 1
    assert res_mixed["verdict"] == "mixed"
    assert compute_hypothesis_verdict(0, [])["verdict"] == "insufficient"


def test_audit_hypotheses_ignores_unverified_and_short(db_conn) -> None:
    _, iids = _seed_run_with_interviews(db_conn, ready_count=2, include_too_short=True)
    repositories.insert_claims(
        db_conn,
        [
            {
                "id": "hc1",
                "run_id": "run-1",
                "interview_id": iids[0],
                "participant_id": "P01",
                "claim_type": "paid_signal",
                "summary": "Pays now",
                "quote": "We hate manual invoice reconciliation every Friday.",
                "verified": 1,
                "verify_reason": "ok",
                "hypothesis_id": "hyp-1",
                "stance": "supports",
            },
            {
                "id": "hc2",
                "run_id": "run-1",
                "interview_id": iids[1],
                "participant_id": "P02",
                "claim_type": "pain",
                "summary": "Unverified",
                "quote": "fake",
                "verified": 0,
                "verify_reason": "not_found",
                "hypothesis_id": "hyp-1",
                "stance": "contradicts",
            },
            {
                "id": "hc3",
                "run_id": "run-1",
                "interview_id": "int-short",
                "participant_id": "P99",
                "claim_type": "objection",
                "summary": "Too short interview",
                "quote": "Participant: Looks neat.",
                "verified": 1,
                "verify_reason": "ok",
                "hypothesis_id": "hyp-1",
                "stance": "contradicts",
            },
        ],
    )
    audit = repositories.audit_hypotheses(db_conn, "run-1")
    assert len(audit) == 1
    assert audit[0]["support"] == 1
    assert audit[0]["contradict"] == 0
    assert audit[0]["verdict"] == "supported"


def test_decisions_append_only_and_optimistic_versioning(db_conn) -> None:
    _seed_run_with_interviews(db_conn, ready_count=1)
    assert not hasattr(repositories, "update_decision")
    assert not hasattr(repositories, "delete_decision")

    theme = repositories.create_theme(db_conn, theme_id="t1", run_id="run-1", title="Initial")
    assert theme["version"] == 1

    with pytest.raises(VersionConflictError):
        repositories.update_theme_with_version(
            db_conn, "t1", expected_version=99, status="approved"
        )

    updated = repositories.update_theme_with_version(
        db_conn, "t1", expected_version=1, status="approved"
    )
    assert updated["version"] == 2
    assert updated["status"] == "approved"

    repositories.append_decision(
        db_conn,
        run_id="run-1",
        theme_id="t1",
        action="approve",
        before_obj={"status": "proposed"},
        after_obj={"status": "approved"},
        note="Confirmed by 4 participants",
    )
    decisions = repositories.list_decisions(db_conn, "run-1")
    assert len(decisions) == 1
    assert decisions[0]["action"] == "approve"


def test_one_active_theme_per_claim_and_transaction_rollback(db_conn) -> None:
    _, iids = _seed_run_with_interviews(db_conn, ready_count=1)
    repositories.insert_claims(
        db_conn,
        [
            {
                "id": "c1",
                "run_id": "run-1",
                "interview_id": iids[0],
                "participant_id": "P01",
                "claim_type": "pain",
                "summary": "Pain",
                "quote": "We hate manual invoice reconciliation every Friday.",
                "verified": 1,
                "verify_reason": "ok",
            }
        ],
    )
    repositories.create_theme(db_conn, theme_id="t1", run_id="run-1", title="Theme 1")
    repositories.create_theme(db_conn, theme_id="t2", run_id="run-1", title="Theme 2")
    repositories.link_theme_claims(db_conn, "run-1", "t1", ["c1"])

    with pytest.raises(ValueError):
        repositories.link_theme_claims(db_conn, "run-1", "t2", ["c1"])

    # Rollback test: failure after insert must revert the entire transaction
    with pytest.raises(RuntimeError):
        with transaction(db_conn):
            repositories.add_run_event(
                db_conn, run_id="run-1", stage="review", level="info", message="Temp event"
            )
            raise RuntimeError("boom")
    assert repositories.list_run_events(db_conn, "run-1") == []


def test_cascade_delete_and_ttl_purge(db_conn) -> None:
    _, iids = _seed_run_with_interviews(db_conn, ready_count=1)
    repositories.add_turns(
        db_conn,
        iids[0],
        [
            {
                "id": "turn-1",
                "idx": 0,
                "speaker": "interviewee",
                "text": "We hate manual invoice reconciliation every Friday.",
                "start_char": 13,
                "end_char": 63,
            }
        ],
    )
    repositories.insert_claims(
        db_conn,
        [
            {
                "id": "c1",
                "run_id": "run-1",
                "interview_id": iids[0],
                "participant_id": "P01",
                "claim_type": "pain",
                "summary": "Pain",
                "quote": "We hate manual invoice reconciliation every Friday.",
                "verified": 1,
                "verify_reason": "ok",
            }
        ],
    )
    repositories.create_theme(db_conn, theme_id="t1", run_id="run-1", title="Theme")
    repositories.link_theme_claims(db_conn, "run-1", "t1", ["c1"])
    repositories.append_decision(
        db_conn, run_id="run-1", theme_id="t1", action="approve", before_obj={}, after_obj={}
    )
    repositories.add_run_event(
        db_conn, run_id="run-1", stage="ingest", level="info", message="Done"
    )
    repositories.add_llm_usage(
        db_conn, run_id="run-1", stage="extract", provider="mock", model="mock-1"
    )

    assert repositories.delete_run(db_conn, "run-1") is True
    for table in (
        "runs",
        "hypotheses",
        "interviews",
        "turns",
        "claims",
        "themes",
        "theme_claims",
        "decisions",
        "run_events",
        "llm_usage",
    ):
        count = db_conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        assert count == 0

    now = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    repositories.create_run(
        db_conn,
        run_id="expired-run",
        token_hash="h1",
        hypotheses=[("h1", "Hyp 1")],
        consent_at=now.isoformat(),
        ttl_hours=1,
        now=now - timedelta(hours=2),
    )
    repositories.create_run(
        db_conn,
        run_id="fresh-run",
        token_hash="h2",
        hypotheses=[("h2", "Hyp 2")],
        consent_at=now.isoformat(),
        ttl_hours=24,
        now=now,
    )
    purged = repositories.purge_expired_runs(db_conn, now.isoformat())
    assert purged == 1
    assert repositories.get_run(db_conn, "expired-run") is None
    assert repositories.get_run(db_conn, "fresh-run") is not None
