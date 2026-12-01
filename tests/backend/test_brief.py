"""Tests for T-024: brief generation, quote/number re-verification, regen, and template fallback."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db
from src.backend.llm.base import MockProvider, ProviderUnavailableError
from src.backend.llm.router import ProviderRouter
from src.backend.main import create_app
from src.backend.pipeline.brief import (
    SectionAllowlist,
    generate_and_save_brief,
    verify_brief_section,
)
from src.backend.pipeline.runner import PipelineStageError
from src.backend.security.ratelimit import SlidingWindowRateLimiter

VERIFIED_QUOTE_1 = "We spend 4 hours every Friday matching vendor PDFs line by line"
VERIFIED_QUOTE_2 = "Without direct NetSuite write-back our team cannot adopt any tool"
VERIFIED_QUOTE_WEAK = "Sometimes auditors ask for CSV exports once a quarter"
REJECTED_QUOTE = "SECRET_REJECTED_THEME_QUOTE_MUST_NEVER_APPEAR"
UNVERIFIED_QUOTE = "SECRET_UNVERIFIED_QUOTE_MUST_NEVER_APPEAR"
TOO_SHORT_QUOTE = "SECRET_TOO_SHORT_INTERVIEW_TEXT"


def _seed_locked_brief_run(
    conn: sqlite3.Connection,
    *,
    run_id: str = "run-brief-1",
    lock: bool = True,
) -> dict[str, str]:
    h1_id = f"{run_id}-h1"
    h2_id = f"{run_id}-h2"
    repositories.create_run(
        conn,
        run_id=run_id,
        token_hash=repositories.hash_token("brief-secret-tok"),
        hypotheses=[
            (h1_id, "Teams lose hours matching vendor PDFs manually."),
            (h2_id, "Teams will adopt alerts without NetSuite write-back."),
        ],
        consent_at="2026-12-01T00:00:00+00:00",
    )

    interviews = [
        ("P01", "ready", f"Participant: {VERIFIED_QUOTE_1}. " + " ".join(["work"] * 160)),
        ("P02", "ready", f"Participant: {VERIFIED_QUOTE_1}. " + " ".join(["work"] * 160)),
        ("P03", "ready", f"Participant: {VERIFIED_QUOTE_2}. " + " ".join(["work"] * 160)),
        ("P04", "ready", f"{VERIFIED_QUOTE_WEAK}. " + " ".join(["work"] * 160)),
        ("P05", "ready", "Participant: Everything runs smoothly. " + " ".join(["work"] * 160)),
        ("P06", "too_short", f"Participant: {TOO_SHORT_QUOTE}."),
    ]
    for pid, status, scrubbed in interviews:
        iid = f"{run_id}-{pid}"
        repositories.add_interview(
            conn,
            interview_id=iid,
            run_id=run_id,
            participant_id=pid,
            source_type="text",
            original_name=f"{pid}.txt",
            scrubbed_text=scrubbed,
            word_count=len(scrubbed.split()),
            status=status,
        )
        turns = [
            {
                "id": f"{iid}-t0",
                "idx": 0,
                "speaker": "unknown" if pid == "P04" else "interviewee",
                "text": scrubbed,
                "start_char": 0,
                "end_char": len(scrubbed),
            }
        ]
        repositories.add_turns(conn, iid, turns)

    c1_id = f"{run_id}-c-p01"
    c2_id = f"{run_id}-c-p02"
    c3_id = f"{run_id}-c-p03"
    c4_id = f"{run_id}-c-p04-weak"
    c5_id = f"{run_id}-c-rejected"
    c6_id = f"{run_id}-c-unverified"

    repositories.insert_claims(
        conn,
        [
            {
                "id": c1_id,
                "run_id": run_id,
                "interview_id": f"{run_id}-P01",
                "participant_id": "P01",
                "claim_type": "pain",
                "summary": "Friday PDF matching takes four hours",
                "quote": VERIFIED_QUOTE_1,
                "start_char": 13,
                "end_char": 13 + len(VERIFIED_QUOTE_1),
                "verified": 1,
                "verify_reason": "ok",
                "hypothesis_id": h1_id,
                "stance": "supports",
            },
            {
                "id": c2_id,
                "run_id": run_id,
                "interview_id": f"{run_id}-P02",
                "participant_id": "P02",
                "claim_type": "pain",
                "summary": "Manual Friday vendor matching",
                "quote": VERIFIED_QUOTE_1,
                "start_char": 13,
                "end_char": 13 + len(VERIFIED_QUOTE_1),
                "verified": 1,
                "verify_reason": "ok",
                "hypothesis_id": h1_id,
                "stance": "supports",
            },
            {
                "id": c3_id,
                "run_id": run_id,
                "interview_id": f"{run_id}-P03",
                "participant_id": "P03",
                "claim_type": "objection",
                "summary": "Refuses tool without NetSuite write-back",
                "quote": VERIFIED_QUOTE_2,
                "start_char": 13,
                "end_char": 13 + len(VERIFIED_QUOTE_2),
                "verified": 1,
                "verify_reason": "ok",
                "hypothesis_id": h2_id,
                "stance": "contradicts",
            },
            {
                "id": c4_id,
                "run_id": run_id,
                "interview_id": f"{run_id}-P04",
                "participant_id": "P04",
                "claim_type": "other",
                "summary": "Quarterly CSV request",
                "quote": VERIFIED_QUOTE_WEAK,
                "start_char": 0,
                "end_char": len(VERIFIED_QUOTE_WEAK),
                "verified": 1,
                "verify_reason": "ok",
                "hypothesis_id": h2_id,
                "stance": "contradicts",
            },
            {
                "id": c5_id,
                "run_id": run_id,
                "interview_id": f"{run_id}-P05",
                "participant_id": "P05",
                "claim_type": "other",
                "summary": "Rejected theme claim",
                "quote": REJECTED_QUOTE,
                "start_char": 0,
                "end_char": len(REJECTED_QUOTE),
                "verified": 1,
                "verify_reason": "ok",
                "hypothesis_id": None,
                "stance": None,
            },
            {
                "id": c6_id,
                "run_id": run_id,
                "interview_id": f"{run_id}-P05",
                "participant_id": "P05",
                "claim_type": "pain",
                "summary": "Hallucinated claim",
                "quote": UNVERIFIED_QUOTE,
                "start_char": None,
                "end_char": None,
                "verified": 0,
                "verify_reason": "not_found",
                "hypothesis_id": h1_id,
                "stance": "supports",
            },
        ],
    )

    t1 = repositories.create_theme(
        conn,
        theme_id=f"{run_id}-theme-pdf",
        run_id=run_id,
        title="Manual PDF matching",
        description="Friday vendor PDF reconciliation",
        position=0,
    )
    repositories.link_theme_claims(conn, run_id, t1["id"], [c1_id, c2_id])

    t2 = repositories.create_theme(
        conn,
        theme_id=f"{run_id}-theme-weak",
        run_id=run_id,
        title="Quarterly audit CSVs",
        description="Infrequent audit CSV requests",
        position=1,
    )
    repositories.link_theme_claims(conn, run_id, t2["id"], [c4_id, c3_id])

    t3 = repositories.create_theme(
        conn,
        theme_id=f"{run_id}-theme-rej",
        run_id=run_id,
        title="Legacy fax archive",
        description="Rare legacy topic",
        position=2,
    )
    repositories.link_theme_claims(conn, run_id, t3["id"], [c5_id])

    repositories.update_run_state(conn, run_id, "awaiting_review")

    repositories.decide_theme_atomic(
        conn,
        run_id=run_id,
        theme_id=t1["id"],
        action="approve",
        expected_version=1,
    )
    repositories.decide_theme_atomic(
        conn,
        run_id=run_id,
        theme_id=t2["id"],
        action="approve",
        expected_version=1,
    )
    repositories.decide_theme_atomic(
        conn,
        run_id=run_id,
        theme_id=t3["id"],
        action="reject",
        expected_version=1,
        note="Irrelevant edge workflow",
    )

    if lock:
        repositories.lock_run_atomic(conn, run_id=run_id, note="Founder locked")

    return {"t_pdf": t1["id"], "t_weak": t2["id"], "t_rej": t3["id"]}


@pytest.fixture()
def brief_db(tmp_path: Path) -> Iterator[tuple[sqlite3.Connection, Settings]]:
    db_file = tmp_path / "brief_test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    settings = Settings(gemini_api_key="AIzaDummyKey", model_extract_primary="mock-model")
    try:
        yield conn, settings
    finally:
        conn.close()


def test_verify_brief_section_pure_rules():
    allowlist = SectionAllowlist(
        normalized_quotes=frozenset({"we spend 4 hours every friday matching vendor pdfs"}),
        raw_quotes=("We spend 4 hours every Friday matching vendor PDFs",),
        participant_ids=frozenset({"P01", "P02"}),
        hypothesis_indices=frozenset({1, 2}),
        allowed_counts=frozenset({2, 5}),
        allowed_percents=frozenset({40}),
        allowed_ratios=frozenset({(2, 5)}),
        passthrough_phrases=("Manual PDF matching",),
    )

    # Valid section: preserves numbers inside verbatim verified quote, contractions, valid P01/H1
    ok_text = (
        "Teams don't want manual steps: 2 of 5 interviewees (40%) cited H1 via P01, saying "
        '"We spend 4 hours every Friday matching vendor PDFs".'
    )
    assert verify_brief_section(ok_text, allowlist) == (True, None)

    # Fabricated double-quoted string
    assert verify_brief_section('Teams said "Everyone hates paying monthly".', allowlist) == (
        False,
        "unverified_quote",
    )

    # Curly quotes fabricated string
    assert verify_brief_section(
        "Teams said \u201cEveryone hates paying monthly\u201d.", allowlist
    ) == (False, "unverified_quote")

    # Paraphrased verified quote
    assert verify_brief_section(
        'P01 said "We spend 4 hours every Monday matching vendor PDFs".', allowlist
    ) == (False, "unverified_quote")

    # Single-quoted fabricated quote containing an apostrophe contraction
    assert verify_brief_section("P01 noted 'We don't ever use spreadsheets'.", allowlist) == (
        False,
        "unverified_quote",
    )

    # Unclosed double quote
    assert verify_brief_section('P01 said "unclosed fake quote', allowlist) == (
        False,
        "unverified_quote",
    )

    # Markdown blockquote with unverified quote
    assert verify_brief_section("> Fabricated blockquote line", allowlist) == (
        False,
        "unverified_quote",
    )

    # Wrong count / ratio / percent / price / participant / hypothesis
    assert verify_brief_section("3 of 5 participants reported pain.", allowlist) == (
        False,
        "number_mismatch",
    )
    assert verify_brief_section("5 of 5 participants reported pain.", allowlist) == (
        False,
        "number_mismatch",
    )
    assert verify_brief_section("50% of participants agreed.", allowlist) == (
        False,
        "number_mismatch",
    )
    assert verify_brief_section("40.5% of participants agreed.", allowlist) == (
        False,
        "number_mismatch",
    )
    assert verify_brief_section("Teams lose $500 monthly.", allowlist) == (
        False,
        "number_mismatch",
    )
    assert verify_brief_section("Participant P05 mentioned this.", allowlist) == (
        False,
        "invalid_reference_id",
    )
    assert verify_brief_section("Hypothesis 3 was supported.", allowlist) == (
        False,
        "invalid_reference_id",
    )


def test_brief_requires_locked_run_not_locked(brief_db):
    conn, settings = brief_db
    _seed_locked_brief_run(conn, run_id="run-unlocked", lock=False)
    router = ProviderRouter(settings, providers=[MockProvider()], conn=conn, run_id="run-unlocked")
    with pytest.raises(PipelineStageError) as exc_info:
        generate_and_save_brief(conn, router, "run-unlocked")
    assert exc_info.value.code == "NOT_LOCKED"


def test_brief_llm_input_isolation_and_rejected_appendix(brief_db):
    conn, settings = brief_db
    ids = _seed_locked_brief_run(conn)
    captured_prompts: list[str] = []

    def _handler(stage: str, _sys: str, user: str) -> str:
        assert stage == "brief"
        captured_prompts.append(user)
        return json.dumps(
            {
                "executive_summary": (
                    "Across 5 interviews and 2 approved themes, H1 had 2 supporting interviews "
                    "while H2 had 2 contradictions."
                ),
                "theme_narratives": {
                    ids["t_pdf"]: (
                        "Manual PDF matching was voiced by 2 of 5 interviewees (40%), "
                        f'including P01: "{VERIFIED_QUOTE_1}".'
                    ),
                    ids["t_weak"]: (
                        "Quarterly audit CSVs appeared in 2 of 5 interviewees (40%), "
                        f'with P04 noting "{VERIFIED_QUOTE_WEAK}".'
                    ),
                },
                "contradictions_summary": "H2 had 2 contradictions across 5 interviews.",
            }
        )

    provider = MockProvider(handler=_handler)
    router = ProviderRouter(settings, providers=[provider], conn=conn, run_id="run-brief-1")
    payload = generate_and_save_brief(conn, router, "run-brief-1")

    assert len(captured_prompts) == 1
    sent = captured_prompts[0]
    assert "Manual PDF matching" in sent
    assert VERIFIED_QUOTE_1 in sent
    assert "Legacy fax archive" not in sent
    assert REJECTED_QUOTE not in sent
    assert UNVERIFIED_QUOTE not in sent
    assert TOO_SHORT_QUOTE not in sent

    assert payload["generated_by"] == "llm_verified"
    assert payload["run_facts"]["ready_interviews"] == 5
    assert [iv["participant_id"] for iv in payload["run_facts"]["too_short_interviews"]] == ["P06"]
    assert payload["method_note"]["excluded_too_short_participants"] == ["P06"]
    assert payload["method_note"]["unlabeled_speaker_participants"] == ["P04"]
    assert payload["rejected_appendix"] == [
        {"id": ids["t_rej"], "title": "Legacy fax archive", "reason": "Irrelevant edge workflow"}
    ]

    # Second call returns persisted brief idempotently with zero extra provider calls
    again = generate_and_save_brief(conn, router, "run-brief-1")
    assert again == payload
    assert len(provider.calls) == 1
    assert repositories.get_run(conn, "run-brief-1")["state"] == "complete"


def test_brief_fabricated_quote_and_wrong_number_rejected_regen_and_fallback(brief_db):
    conn, settings = brief_db
    ids = _seed_locked_brief_run(conn)

    # Initial response injects fabricated quote in executive_summary and wrong count (9/5) in t_pdf,
    # while t_weak and contradictions_summary are valid.
    # Regen for executive_summary succeeds; regen for t_pdf repeats wrong percent (99%) -> template.
    responses = [
        json.dumps(
            {
                "executive_summary": (
                    'Founders said "This invented quote is completely fabricated".'
                ),
                "theme_narratives": {
                    ids["t_pdf"]: "Manual PDF matching hit 9 of 5 interviews (99%).",
                    ids["t_weak"]: (
                        f'Quarterly audit CSVs appeared in 2 of 5 (40%): "{VERIFIED_QUOTE_WEAK}".'
                    ),
                },
                "contradictions_summary": "H2 had 2 contradictions out of 5 interviews.",
            }
        ),
        # Regen 1: executive_summary -> clean verified text
        json.dumps({"text": "Reviewed 5 ready interviews across 2 approved themes."}),
        # Regen 2: t_pdf -> still fabricates 99% -> must fall back to deterministic template
        json.dumps({"text": "Manual PDF matching appeared in 99% of interviews."}),
    ]
    provider = MockProvider(responses=responses)
    router = ProviderRouter(settings, providers=[provider], conn=conn, run_id="run-brief-1")
    payload = generate_and_save_brief(conn, router, "run-brief-1")

    assert len(provider.calls) == 3
    assert payload["generated_by"] == "llm_partial_template"
    assert payload["executive_summary"] == "Reviewed 5 ready interviews across 2 approved themes."
    assert payload["verification_report"]["executive_summary_source"] == "llm_regenerated"
    assert payload["verification_report"]["theme_sources"][ids["t_pdf"]] == "template"
    assert payload["verification_report"]["theme_sources"][ids["t_weak"]] == "llm"

    t_pdf_out = next(t for t in payload["approved_themes"] if t["id"] == ids["t_pdf"])
    assert "This invented quote" not in json.dumps(payload)
    assert "99%" not in t_pdf_out["narrative"]
    assert "2 of 5 ready interviewees (40%)" in t_pdf_out["narrative"]

    # Check run_events logged verification warnings without leaking raw fabricated quote text
    events = repositories.list_run_events(conn, "run-brief-1", limit=20)
    event_messages = " ".join(e["message"] for e in events)
    assert "This invented quote" not in event_messages
    assert "failed verification" in event_messages


def test_brief_template_fallback_when_all_providers_down(brief_db):
    conn, settings = brief_db
    ids = _seed_locked_brief_run(conn)

    failing = MockProvider(
        responses=[
            ProviderUnavailableError("Down 1"),
            ProviderUnavailableError("Down 2"),
        ]
    )
    router = ProviderRouter(settings, providers=[failing], conn=conn, run_id="run-brief-1")
    payload = generate_and_save_brief(conn, router, "run-brief-1")

    assert payload["generated_by"] == "template"
    assert payload["verification_report"]["executive_summary_source"] == "template"
    assert payload["verification_report"]["contradictions_source"] == "template"
    assert all(
        src == "template" for src in payload["verification_report"]["theme_sources"].values()
    )
    assert len(payload["approved_themes"]) == 2
    assert payload["rejected_appendix"] == [
        {"id": ids["t_rej"], "title": "Legacy fax archive", "reason": "Irrelevant edge workflow"}
    ]
    assert payload["method_note"]["thresholds"]["weak_signal_share_lt"] == 0.30
    assert payload["method_note"]["thresholds"]["hypothesis_supported_min_support"] == 0.50
    assert repositories.get_run(conn, "run-brief-1")["state"] == "complete"

    stored = repositories.get_brief(conn, "run-brief-1")
    assert stored is not None
    assert "## How This Was Verified" in stored["markdown"]
    assert "## Rejected by Founder (Appendix)" in stored["markdown"]
    assert REJECTED_QUOTE not in stored["markdown"]
    assert UNVERIFIED_QUOTE not in stored["markdown"]


def test_brief_api_not_locked_and_template_fallback(tmp_path: Path):
    db_file = tmp_path / "brief_api.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        _seed_locked_brief_run(conn, run_id="run-api-unlocked", lock=False)
        _seed_locked_brief_run(conn, run_id="run-api-locked", lock=True)
    finally:
        conn.close()

    settings = Settings(
        gemini_api_key="AIzaDummyKey",
        model_extract_primary="mock-model",
        database_url=str(db_file),
    )

    def _down_router_factory(r_conn: sqlite3.Connection, run_id: str) -> ProviderRouter:
        return ProviderRouter(
            settings,
            providers=[MockProvider(responses=[ProviderUnavailableError("All down")])],
            conn=r_conn,
            run_id=run_id,
        )

    app = create_app(
        settings=settings,
        rate_limiter=SlidingWindowRateLimiter(),
        router_factory=_down_router_factory,
    )
    headers = {"X-Run-Token": "brief-secret-tok"}
    with TestClient(app) as client:
        unlocked = client.get("/api/runs/run-api-unlocked/brief", headers=headers)
        assert unlocked.status_code == 409
        assert unlocked.json()["error"]["code"] == "NOT_LOCKED"

        ok_json = client.get("/api/runs/run-api-locked/brief?format=json", headers=headers)
        assert ok_json.status_code == 200
        body = ok_json.json()
        assert body["generated_by"] == "template"
        assert body["run_facts"]["ready_interviews"] == 5

        ok_md = client.get("/api/runs/run-api-locked/brief?format=md", headers=headers)
        assert ok_md.status_code == 200
        assert "attachment; filename=" in ok_md.headers["content-disposition"]
        assert "# VeriSynth Decision Brief" in ok_md.text
        assert "Irrelevant edge workflow" in ok_md.text
        assert REJECTED_QUOTE not in ok_md.text
