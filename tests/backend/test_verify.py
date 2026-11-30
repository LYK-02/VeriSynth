"""Tests for T-015: deterministic quote verification (pure checks and DB wrapper)."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db
from src.backend.pipeline.ingest import ParsedTurn, ingest_interview, parse_turns
from src.backend.pipeline.verify import run_verify_stage, verify_claim

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"

SAMPLE_SCRUBBED_TEXT = (
    "Interviewer: Tell me about your experience with the product.\n"
    "Participant: I really struggled with the onboarding flow because "
    "it was confusing and took way too long to complete.\n"
    "\n"
    "Participant: Also, our team wasted hours every Friday re-checking spreadsheet formulas.\n"
    "Interviewer: Can you elaborate on that?\n"
    "Participant: Sure, the sign-up form had too many fields and "
    "the validation messages were unclear and unhelpful to new users.\n"
)


def _make_turns(scrubbed_text: str = SAMPLE_SCRUBBED_TEXT) -> list[ParsedTurn]:
    return parse_turns(scrubbed_text, source_type="text")


SAMPLE_TURNS = _make_turns()

EXACT_QUOTE = (
    "I really struggled with the onboarding flow because "
    "it was confusing and took way too long to complete"
)


def test_exact_quote_verified_with_exact_offsets():
    result = verify_claim(
        claim_id="c1",
        quote=EXACT_QUOTE,
        participant_id="P01",
        scrubbed_text=SAMPLE_SCRUBBED_TEXT,
        turns=SAMPLE_TURNS,
    )
    assert result.verified == 1
    assert result.verify_reason == "ok"
    assert result.start_char is not None
    assert result.end_char is not None
    extracted = SAMPLE_SCRUBBED_TEXT[result.start_char : result.end_char]
    assert extracted == EXACT_QUOTE


def test_offsets_prefer_interviewee_turn_when_interviewer_echoes_phrase():
    """Echoed phrases from interviewer must not steal offsets from interviewee."""
    text = (
        "Interviewer: Did you really struggle with the onboarding flow yesterday?\n"
        "Participant: Yes, we really struggle with the onboarding flow every month.\n"
    )
    turns = parse_turns(text, source_type="text")
    result = verify_claim(
        claim_id="echo-1",
        quote="really struggle with the onboarding flow",
        participant_id="P01",
        scrubbed_text=text,
        turns=turns,
    )
    assert result.verified == 1
    assert result.verify_reason == "ok"
    assert result.start_char is not None
    assert result.end_char is not None
    assert text[result.start_char : result.end_char] == "really struggle with the onboarding flow"
    assert result.start_char > text.index("Participant:")


def test_paraphrase_rejected():
    result = verify_claim(
        claim_id="c2",
        quote=(
            "The user had difficulty with the initial setup "
            "process and found it quite time-consuming overall"
        ),
        participant_id="P01",
        scrubbed_text=SAMPLE_SCRUBBED_TEXT,
        turns=SAMPLE_TURNS,
    )
    assert result.verified == 0
    assert result.verify_reason == "not_found"
    assert result.start_char is None
    assert result.end_char is None


def test_planted_fake_quote_rejected_100_percent():
    fake_quotes = [
        "We absolutely love the premium subscription and would pay triple the price happily",
        "Every single invoice reconciles itself automatically inside our spreadsheet daily",
        "Our controller asked us to wire two thousand dollars immediately for an annual license",
        "Compliance never delays any purchasing decision at our organization",
        "We already replaced our accounting software with a custom weekend script",
    ]
    for idx, fake in enumerate(fake_quotes):
        result = verify_claim(
            claim_id=f"fake-{idx}",
            quote=fake,
            participant_id="P01",
            scrubbed_text=SAMPLE_SCRUBBED_TEXT,
            turns=SAMPLE_TURNS,
        )
        assert result.verified == 0
        assert result.verify_reason == "not_found"
        assert result.start_char is None
        assert result.end_char is None


def test_interviewer_quote_rejected():
    result = verify_claim(
        claim_id="c4",
        quote="Tell me about your experience with the product",
        participant_id="P01",
        scrubbed_text=SAMPLE_SCRUBBED_TEXT,
        turns=SAMPLE_TURNS,
    )
    assert result.verified == 0
    assert result.verify_reason == "wrong_speaker"
    assert result.start_char is None


def test_quote_spanning_two_interviewee_turns_rejected():
    """A quote stitched across two adjacent interviewee turns must fail as not_found."""
    cross_interviewee = (
        "it was confusing and took way too long to complete. "
        "Also, our team wasted hours every Friday"
    )
    result = verify_claim(
        claim_id="c5-adj",
        quote=cross_interviewee,
        participant_id="P01",
        scrubbed_text=SAMPLE_SCRUBBED_TEXT,
        turns=SAMPLE_TURNS,
    )
    assert result.verified == 0
    assert result.verify_reason == "not_found"


def test_quote_spanning_interviewer_and_interviewee_turns_rejected():
    """A quote spanning an interviewee turn and an interviewer question must fail."""
    cross_mixed = (
        "Also, our team wasted hours every Friday re-checking spreadsheet formulas. "
        "Can you elaborate on that?"
    )
    result = verify_claim(
        claim_id="c5-mix",
        quote=cross_mixed,
        participant_id="P01",
        scrubbed_text=SAMPLE_SCRUBBED_TEXT,
        turns=SAMPLE_TURNS,
    )
    assert result.verified == 0
    assert result.verify_reason == "not_found"


def test_curly_quotes_case_double_spaces_and_dashes_still_verify():
    text = (
        "Participant: “I really  struggled” with the\u2014onboarding flow "
        "because setup took way too long.\n"
    )
    turns = parse_turns(text, source_type="text")
    mangled_quote = (
        '\u201c"I   REALLY struggled" with the-onboarding flow '
        "because  setup took way too long\u201d"
    )
    result = verify_claim(
        claim_id="c6",
        quote=mangled_quote,
        participant_id="P01",
        scrubbed_text=text,
        turns=turns,
    )
    assert result.verified == 1
    assert result.verify_reason == "ok"
    assert result.start_char is not None
    assert result.end_char is not None
    assert "struggled" in text[result.start_char : result.end_char].lower()


def test_cross_participant_attribution_rejected():
    scrubbed_a = (
        "Participant: I really struggled with the onboarding flow "
        "because it was confusing and took way too long to complete.\n"
    )
    scrubbed_b = (
        "Participant: The dashboard is intuitive and helps me track "
        "my metrics every single day without any issues whatsoever.\n"
    )
    turns_a = parse_turns(scrubbed_a, source_type="text")
    turns_b = parse_turns(scrubbed_b, source_type="text")

    ok_a = verify_claim(
        claim_id="ca",
        quote="I really struggled with the onboarding flow because it was confusing",
        participant_id="P01",
        scrubbed_text=scrubbed_a,
        turns=turns_a,
        interview_participant_id="P01",
    )
    assert ok_a.verified == 1

    wrong_target = verify_claim(
        claim_id="cb",
        quote="I really struggled with the onboarding flow because it was confusing",
        participant_id="P02",
        scrubbed_text=scrubbed_b,
        turns=turns_b,
        interview_participant_id="P02",
    )
    assert wrong_target.verified == 0
    assert wrong_target.verify_reason == "not_found"

    # Also rejected if someone attaches participant A's text while claiming participant_id=B
    mismatched_id = verify_claim(
        claim_id="cc",
        quote="I really struggled with the onboarding flow because it was confusing",
        participant_id="P02",
        scrubbed_text=scrubbed_a,
        turns=turns_a,
        interview_participant_id="P01",
    )
    assert mismatched_id.verified == 0
    assert mismatched_id.verify_reason == "not_found"


def test_length_boundaries_5_to_60_words():
    words_60 = [f"w{i}" for i in range(60)]
    text = f"Participant: {' '.join(words_60)} extra trailing words.\n"
    turns = parse_turns(text, source_type="text")

    too_short = verify_claim(
        claim_id="len-4",
        quote=" ".join(words_60[:4]),
        participant_id="P01",
        scrubbed_text=text,
        turns=turns,
    )
    assert too_short.verified == 0
    assert too_short.verify_reason == "too_short"

    exact_min = verify_claim(
        claim_id="len-5",
        quote=" ".join(words_60[:5]),
        participant_id="P01",
        scrubbed_text=text,
        turns=turns,
    )
    assert exact_min.verified == 1
    assert exact_min.verify_reason == "ok"

    exact_max = verify_claim(
        claim_id="len-60",
        quote=" ".join(words_60),
        participant_id="P01",
        scrubbed_text=text,
        turns=turns,
    )
    assert exact_max.verified == 1
    assert exact_max.verify_reason == "ok"

    too_long = verify_claim(
        claim_id="len-61",
        quote=" ".join([*words_60, "extra"]),
        participant_id="P01",
        scrubbed_text=text,
        turns=turns,
    )
    assert too_long.verified == 0
    assert too_long.verify_reason == "too_long"


def test_unknown_speaker_allowed_only_when_transcript_has_no_labels():
    unlabeled = (
        "I really struggled with the onboarding flow because "
        "it was confusing and took way too long to complete.\n"
    )
    unlabeled_turns = parse_turns(unlabeled, source_type="text")
    assert all(t.speaker == "unknown" for t in unlabeled_turns)

    res_unlabeled = verify_claim(
        claim_id="u1",
        quote="I really struggled with the onboarding flow because it was confusing",
        participant_id="P01",
        scrubbed_text=unlabeled,
        turns=unlabeled_turns,
    )
    assert res_unlabeled.verified == 1
    assert res_unlabeled.verify_reason == "ok"

    labeled_with_preamble = (
        "Meeting notes recorded before the speaker labels started here.\n\n"
        "Interviewer: Welcome.\n"
        "Participant: Actually our billing workflow takes hours every week.\n"
    )
    labeled_turns = parse_turns(labeled_with_preamble, source_type="text")
    res_preamble = verify_claim(
        claim_id="u2",
        quote="Meeting notes recorded before the speaker labels started",
        participant_id="P01",
        scrubbed_text=labeled_with_preamble,
        turns=labeled_turns,
    )
    assert res_preamble.verified == 0
    assert res_preamble.verify_reason == "wrong_speaker"


def test_benchmark_seeded_quotes_verify_and_planted_fake_fails():
    """Every ground-truth quote in expected_counts.json verifies; planted fake is rejected."""
    expected = json.loads((FIXTURES_DIR / "expected_counts.json").read_text(encoding="utf-8"))
    ingested = {}
    for idx in range(1, 12):
        pid = f"P{idx:02d}"
        raw = (FIXTURES_DIR / "benchmark" / f"{pid}.txt").read_bytes()
        ingested[pid] = ingest_interview(
            participant_id=pid,
            source_type="text",
            raw_bytes=raw,
            original_name=f"{pid}.txt",
        )

    for theme in expected["themes"]:
        for claim in theme["claims"]:
            pid = claim["participant_id"]
            iv = ingested[pid]
            res = verify_claim(
                claim_id=f"{theme['id']}-{pid}",
                quote=claim["quote"],
                participant_id=pid,
                scrubbed_text=iv.scrubbed_text,
                turns=iv.turns,
                interview_participant_id=iv.participant_id,
            )
            assert res.verified == 1, f"Seeded quote failed for {pid}: {res}"
            assert res.verify_reason == "ok"
            assert res.start_char is not None and res.end_char is not None
            assert iv.scrubbed_text[res.start_char : res.end_char]

            fake_res = verify_claim(
                claim_id=f"fake-{pid}",
                quote="This planted quote was never spoken by any participant in the interview",
                participant_id=pid,
                scrubbed_text=iv.scrubbed_text,
                turns=iv.turns,
                interview_participant_id=iv.participant_id,
            )
            assert fake_res.verified == 0
            assert fake_res.verify_reason == "not_found"


@pytest.fixture()
def verify_db(tmp_path: Path):
    db_file = tmp_path / "verify_test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        repositories.create_run(
            conn,
            run_id="run-v1",
            token_hash=repositories.hash_token("tok-v"),
            hypotheses=[("hyp-1", "Users struggle with onboarding")],
            consent_at="2026-11-30T00:00:00+00:00",
        )
        for pid, iid, text in (
            ("P01", "int-P01", SAMPLE_SCRUBBED_TEXT),
            ("P02", "int-P02", "Participant: Everything runs smoothly every week for us.\n"),
        ):
            repositories.add_interview(
                conn,
                interview_id=iid,
                run_id="run-v1",
                participant_id=pid,
                source_type="text",
                original_name=f"{pid}.txt",
                scrubbed_text=text,
                word_count=len(text.split()),
                status="ready",
            )
            turns = parse_turns(text, source_type="text")
            repositories.add_turns(
                conn,
                iid,
                [
                    {
                        "id": str(uuid.uuid4()),
                        "idx": t.idx,
                        "speaker": t.speaker,
                        "text": t.text,
                        "start_char": t.start_char,
                        "end_char": t.end_char,
                    }
                    for t in turns
                ],
            )

        repositories.insert_claims(
            conn,
            [
                {
                    "id": "claim-ok",
                    "run_id": "run-v1",
                    "interview_id": "int-P01",
                    "participant_id": "P01",
                    "claim_type": "pain",
                    "summary": "Struggled with onboarding",
                    "quote": EXACT_QUOTE,
                    "start_char": None,
                    "end_char": None,
                    "verified": 0,
                    "verify_reason": None,
                    "hypothesis_id": "hyp-1",
                    "stance": "supports",
                },
                {
                    "id": "claim-fake",
                    "run_id": "run-v1",
                    "interview_id": "int-P01",
                    "participant_id": "P01",
                    "claim_type": "pain",
                    "summary": "Fake claim",
                    "quote": (
                        "We absolutely love the premium subscription "
                        "and would pay triple the price happily"
                    ),
                    "start_char": None,
                    "end_char": None,
                    "verified": 0,
                    "verify_reason": None,
                    "hypothesis_id": None,
                    "stance": None,
                },
                {
                    "id": "claim-interviewer",
                    "run_id": "run-v1",
                    "interview_id": "int-P01",
                    "participant_id": "P01",
                    "claim_type": "other",
                    "summary": "Interviewer prompt",
                    "quote": "Tell me about your experience with the product",
                    "start_char": None,
                    "end_char": None,
                    "verified": 0,
                    "verify_reason": None,
                    "hypothesis_id": None,
                    "stance": None,
                },
                {
                    "id": "claim-cross-pid",
                    "run_id": "run-v1",
                    "interview_id": "int-P01",
                    "participant_id": "P02",
                    "claim_type": "pain",
                    "summary": "Attributed to wrong participant",
                    "quote": EXACT_QUOTE,
                    "start_char": None,
                    "end_char": None,
                    "verified": 0,
                    "verify_reason": None,
                    "hypothesis_id": None,
                    "stance": None,
                },
                {
                    "id": "claim-short",
                    "run_id": "run-v1",
                    "interview_id": "int-P01",
                    "participant_id": "P01",
                    "claim_type": "other",
                    "summary": "Short",
                    "quote": "I struggled",
                    "start_char": None,
                    "end_char": None,
                    "verified": 0,
                    "verify_reason": None,
                    "hypothesis_id": None,
                    "stance": None,
                },
            ],
        )
        yield conn
    finally:
        conn.close()


def test_run_verify_stage_updates_claims_and_logs_event(verify_db):
    result = run_verify_stage(verify_db, "run-v1")

    assert result.total_claims == 5
    assert result.verified_ok == 1
    assert result.rejected_not_found == 2
    assert result.rejected_wrong_speaker == 1
    assert result.rejected_too_short == 1
    assert result.rejected_too_long == 0

    claims = repositories.list_claims(verify_db, "run-v1")
    by_id = {c["id"]: c for c in claims}

    assert by_id["claim-ok"]["verified"] == 1
    assert by_id["claim-ok"]["verify_reason"] == "ok"
    assert by_id["claim-ok"]["start_char"] is not None
    assert by_id["claim-ok"]["end_char"] is not None

    assert by_id["claim-fake"]["verified"] == 0
    assert by_id["claim-fake"]["verify_reason"] == "not_found"

    assert by_id["claim-interviewer"]["verified"] == 0
    assert by_id["claim-interviewer"]["verify_reason"] == "wrong_speaker"

    assert by_id["claim-cross-pid"]["verified"] == 0
    assert by_id["claim-cross-pid"]["verify_reason"] == "not_found"

    assert by_id["claim-short"]["verified"] == 0
    assert by_id["claim-short"]["verify_reason"] == "too_short"

    events = verify_db.execute(
        "SELECT * FROM run_events WHERE run_id = ? AND stage = 'verify'",
        ("run-v1",),
    ).fetchall()
    assert len(events) == 1
    assert "1 ok" in events[0]["message"]
