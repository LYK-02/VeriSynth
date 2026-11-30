"""Tests for T-020: theme clustering constraints, Unthemed fallback, and audit stage."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db
from src.backend.llm.base import MockProvider
from src.backend.llm.router import ProviderRouter
from src.backend.pipeline.audit import run_audit_stage
from src.backend.pipeline.cluster import run_cluster_stage


@pytest.fixture()
def cluster_db(tmp_path: Path):
    db_file = tmp_path / "cluster_test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        repositories.create_run(
            conn,
            run_id="run-c1",
            token_hash=repositories.hash_token("tok-c"),
            hypotheses=[
                ("h1", "Users waste hours reconciling vendor PDFs manually."),
                ("h2", "Teams will pay for Slack alerts without ERP write-back."),
            ],
            consent_at="2026-11-30T00:00:00+00:00",
        )
        for pid, status in (
            ("P01", "ready"),
            ("P02", "ready"),
            ("P03", "ready"),
            ("P12", "too_short"),
        ):
            repositories.add_interview(
                conn,
                interview_id=f"int-{pid}",
                run_id="run-c1",
                participant_id=pid,
                source_type="text",
                original_name=f"{pid}.txt",
                scrubbed_text=(
                    f"Participant: RAW_TRANSCRIPT_MARKER_{pid} verified quote words here.\n"
                ),
                word_count=200 if status == "ready" else 50,
                status=status,
            )

        repositories.insert_claims(
            conn,
            [
                {
                    "id": "c-v1",
                    "run_id": "run-c1",
                    "interview_id": "int-P01",
                    "participant_id": "P01",
                    "claim_type": "pain",
                    "summary": "Manual PDF entry wastes hours",
                    "quote": "VERBATIM_QUOTE_MARKER_NEVER_SENT_TO_CLUSTER one",
                    "start_char": 10,
                    "end_char": 40,
                    "verified": 1,
                    "verify_reason": "ok",
                    "hypothesis_id": "h1",
                    "stance": "supports",
                },
                {
                    "id": "c-v2",
                    "run_id": "run-c1",
                    "interview_id": "int-P01",
                    "participant_id": "P01",
                    "claim_type": "pain",
                    "summary": "Duplicate P01 complaint on manual PO matching",
                    "quote": "VERBATIM_QUOTE_MARKER_NEVER_SENT_TO_CLUSTER two",
                    "start_char": 45,
                    "end_char": 75,
                    "verified": 1,
                    "verify_reason": "ok",
                    "hypothesis_id": "h1",
                    "stance": "supports",
                },
                {
                    "id": "c-v3",
                    "run_id": "run-c1",
                    "interview_id": "int-P02",
                    "participant_id": "P02",
                    "claim_type": "pain",
                    "summary": "Slow PO reconciliation every Monday",
                    "quote": "VERBATIM_QUOTE_MARKER_NEVER_SENT_TO_CLUSTER three",
                    "start_char": 10,
                    "end_char": 40,
                    "verified": 1,
                    "verify_reason": "ok",
                    "hypothesis_id": "h1",
                    "stance": "supports",
                },
                {
                    "id": "c-orphan",
                    "run_id": "run-c1",
                    "interview_id": "int-P03",
                    "participant_id": "P03",
                    "claim_type": "objection",
                    "summary": "Refused Slack bot without ERP write-back",
                    "quote": "VERBATIM_QUOTE_MARKER_NEVER_SENT_TO_CLUSTER four",
                    "start_char": 10,
                    "end_char": 40,
                    "verified": 1,
                    "verify_reason": "ok",
                    "hypothesis_id": "h2",
                    "stance": "contradicts",
                },
                {
                    "id": "c-unverified",
                    "run_id": "run-c1",
                    "interview_id": "int-P03",
                    "participant_id": "P03",
                    "claim_type": "pain",
                    "summary": "Unverified claim must be ignored",
                    "quote": "fabricated quote",
                    "start_char": None,
                    "end_char": None,
                    "verified": 0,
                    "verify_reason": "not_found",
                    "hypothesis_id": "h1",
                    "stance": "supports",
                },
                {
                    "id": "c-short-iv",
                    "run_id": "run-c1",
                    "interview_id": "int-P12",
                    "participant_id": "P12",
                    "claim_type": "pain",
                    "summary": "Claim from too_short interview ignored",
                    "quote": "short interview words one two",
                    "start_char": 5,
                    "end_char": 30,
                    "verified": 1,
                    "verify_reason": "ok",
                    "hypothesis_id": "h1",
                    "stance": "supports",
                },
            ],
        )
        yield conn
    finally:
        conn.close()


def test_cluster_filters_hallucinated_ids_dedups_and_buckets_orphans(cluster_db):
    settings = Settings(gemini_api_key="test-key", model_cluster_primary="mock-model")
    mock = MockProvider(
        responses=[
            json.dumps(
                {
                    "themes": [
                        {
                            "title": "Manual PO matching delays",
                            "description": "Finance teams spend too much time reconciling PDFs.",
                            "claim_ids": [
                                "c-v1",
                                "c-v2",
                                "c-v3",
                                "hallucinated-999",
                                "c-unverified",
                            ],
                        },
                        {
                            "title": "Duplicate-only bucket",
                            "description": "Already assigned claim plus invalid claim id.",
                            "claim_ids": ["c-v1", "c-short-iv"],
                        },
                    ]
                }
            )
        ]
    )
    router = ProviderRouter(settings, providers=[mock], conn=cluster_db, run_id="run-c1")

    res = run_cluster_stage(cluster_db, router, "run-c1")

    # Prompt hygiene: no raw transcript markers, quotes, or precomputed counts; minimal tuple only
    assert len(mock.calls) == 1
    _stage, _sys, user_prompt = mock.calls[0]
    assert "RAW_TRANSCRIPT_MARKER" not in user_prompt
    assert "VERBATIM_QUOTE_MARKER" not in user_prompt
    assert "c-unverified" not in user_prompt
    assert "c-short-iv" not in user_prompt
    payload = json.loads(
        user_prompt.split("<<<BEGIN_VERIFIED_CLAIMS>>>\n", 1)[1].split(
            "\n<<<END_VERIFIED_CLAIMS>>>", 1
        )[0]
    )
    assert [sorted(item.keys()) for item in payload] == [
        ["claim_id", "participant_id", "summary", "type"] for _ in payload
    ]

    # Empty/duplicate-only bucket skipped; c-orphan routed to Unthemed
    assert res.themes_created == 2
    assert res.claims_assigned == 4
    assert res.orphan_claims == 1
    assert res.dropped_unknown_claim_ids == 3  # hallucinated-999, c-unverified, c-short-iv
    assert res.duplicate_claim_assignments == 1  # c-v1 repeated

    # Every verified ready claim belongs to exactly one active theme
    rows = cluster_db.execute("""
        SELECT tc.claim_id, COUNT(*) AS cnt
        FROM theme_claims tc
        JOIN themes t ON t.id = tc.theme_id
        WHERE t.run_id = 'run-c1' AND t.status IN ('proposed', 'approved')
        GROUP BY tc.claim_id
        """).fetchall()
    assigned_map = {r["claim_id"]: int(r["cnt"]) for r in rows}
    assert assigned_map == {"c-v1": 1, "c-v2": 1, "c-v3": 1, "c-orphan": 1}

    # SQL participant count: P01 (c-v1, c-v2) + P02 = 2 unique participants out of 3 ready
    by_title = {t["title"]: t for t in res.theme_counts}
    assert by_title["Manual PO matching delays"]["unique_participants"] == 2
    assert by_title["Manual PO matching delays"]["total_interviewees"] == 3
    assert by_title["Manual PO matching delays"]["share"] == pytest.approx(2 / 3, abs=1e-4)
    assert by_title["Unthemed"]["unique_participants"] == 1

    # Warning logged in run_events for hallucinated/duplicate cleanup
    events = repositories.list_run_events(cluster_db, "run-c1", limit=20)
    assert any(e["level"] == "warning" and "unknown claim_id" in e["message"] for e in events)


def test_cluster_skips_llm_when_no_verified_claims(tmp_path: Path):
    db_file = tmp_path / "empty_cluster.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        repositories.create_run(
            conn,
            run_id="run-empty",
            token_hash=repositories.hash_token("tok-e"),
            hypotheses=[("h1", "Hypothesis text long enough")],
            consent_at="2026-11-30T00:00:00+00:00",
        )
        settings = Settings(gemini_api_key="test-key", model_cluster_primary="mock-model")
        mock = MockProvider(responses=[json.dumps({"themes": []})])
        router = ProviderRouter(settings, providers=[mock], conn=conn, run_id="run-empty")

        res = run_cluster_stage(conn, router, "run-empty")
        assert res.themes_created == 0
        assert res.claims_assigned == 0
        assert len(mock.calls) == 0
    finally:
        conn.close()


def test_audit_stage_runs_sql_counts_and_verdicts(cluster_db):
    settings = Settings(gemini_api_key="test-key", model_cluster_primary="mock-model")
    mock = MockProvider(
        responses=[
            json.dumps(
                {
                    "themes": [
                        {
                            "title": "Theme A",
                            "description": "Pain claims",
                            "claim_ids": ["c-v1", "c-v2", "c-v3"],
                        },
                        {
                            "title": "Theme B",
                            "description": "Objection",
                            "claim_ids": ["c-orphan"],
                        },
                    ]
                }
            )
        ]
    )
    router = ProviderRouter(settings, providers=[mock], conn=cluster_db, run_id="run-c1")
    run_cluster_stage(cluster_db, router, "run-c1")

    audit = run_audit_stage(cluster_db, "run-c1")
    assert audit.ready_interviews == 3
    assert audit.verified_claims == 5
    assert audit.unverified_claims == 1

    hyps = {h["hypothesis_id"]: h for h in audit.hypotheses}
    assert hyps["h1"]["verdict"] == "supported"
    assert hyps["h1"]["support"] == 2
    assert hyps["h2"]["verdict"] == "contradicted"
    assert hyps["h2"]["contradict"] == 1
