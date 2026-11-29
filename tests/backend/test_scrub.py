"""Tests for T-011/T-012: ingest, speaker parsing, PII scrub, normalize, and chunking."""

from __future__ import annotations

import pytest
from src.backend.pipeline.ingest import (
    MAX_TEXT_BYTES,
    IngestError,
    find_duplicate_participant,
    ingest_interview,
    parse_turns,
    sanitize_filename,
)
from src.backend.pipeline.scrub import scrub_text
from src.backend.util.chunking import DEFAULT_MAX_CHUNK_TOKENS, chunk_turns, estimate_tokens
from src.backend.util.normalize import normalize_quote, normalize_text, normalize_with_map


def test_scrub_removes_all_pii_types_and_preserves_labels() -> None:
    raw = (
        "Interviewer: Hi P01, check https://acme.example.com/demo or www.acme.io.\n"
        "Participant: Reach me at john.doe@acme.com or +1 (415) 555-0192 or 555-0199.\n"
        "P01: Account ID 987654321 and SSN 123-45-6789 from 2026 cost 100-200.\n"
    )
    res = scrub_text(raw, names_to_scrub=["John Doe", "Ann", "Participant", "P01"])
    assert "john.doe@acme.com" not in res.text
    assert "415" not in res.text
    assert "555-0199" not in res.text
    assert "acme.example.com" not in res.text
    assert "www.acme.io" not in res.text
    assert "987654321" not in res.text
    assert "123-45-6789" not in res.text
    assert "[URL]" in res.text
    assert "[EMAIL]" in res.text
    assert "[PHONE]" in res.text
    assert "[ID]" in res.text
    # Labels and non-PII short numeric ranges remain untouched
    assert res.text.startswith("Interviewer:")
    assert "Participant:" in res.text
    assert "P01:" in res.text
    assert "2026" in res.text
    assert "100-200" in res.text


def test_scrub_names_case_insensitive_whole_word_only() -> None:
    raw = (
        "Participant: John Smith met john and ANN yesterday. "
        "Our annual report from Hannah mentioned johnathan."
    )
    res = scrub_text(raw, names_to_scrub=["John", "John Smith", "Ann"])
    assert "John Smith" not in res.text
    assert " john " not in res.text
    assert "ANN" not in res.text
    assert res.text.count("[NAME]") == 3
    # Whole-word protection: annual, Hannah, johnathan stay intact
    assert "annual" in res.text
    assert "Hannah" in res.text
    assert "johnathan" in res.text


def test_parse_turns_qa_and_multiline_offsets() -> None:
    text = (
        "Q: How do you track discovery calls?\n"
        "A: We paste notes into spreadsheets.\n"
        "It takes four hours every Friday.\n"
        "Q: Anything else?\n"
    )
    turns = parse_turns(text)
    assert [t.speaker for t in turns] == ["interviewer", "interviewee", "interviewer"]
    assert turns[1].text == "We paste notes into spreadsheets.\nIt takes four hours every Friday."
    for turn in turns:
        assert text[turn.start_char : turn.end_char] == turn.text


def test_parse_turns_vtt_preserves_timestamps_and_classifies_voices() -> None:
    vtt = (
        "WEBVTT\n\n"
        "NOTE internal call\n\n"
        "1\n"
        "00:00:01.000 --> 00:00:04.500\n"
        "<v Interviewer>What takes the most time?</v>\n\n"
        "2\n"
        "00:00:05.000 --> 00:00:10.000\n"
        "<v Sarah>Manual invoice checks take hours every week.</v>\n"
    )
    scrubbed = scrub_text(vtt, names_to_scrub=["Sarah"])
    assert "00:00:01.000 --> 00:00:04.500" in scrubbed.text
    assert "[NAME]" in scrubbed.text
    turns = parse_turns(scrubbed.text, source_type="vtt")
    assert len(turns) == 2
    assert turns[0].speaker == "interviewer"
    assert turns[0].text == "What takes the most time?"
    assert turns[1].speaker == "interviewee"
    assert turns[1].text == "Manual invoice checks take hours every week."
    for turn in turns:
        assert scrubbed.text[turn.start_char : turn.end_char] == turn.text


def test_parse_turns_unlabeled_text_becomes_unknown() -> None:
    notes = "First paragraph of messy field notes.\n\nSecond observation without speaker tags."
    turns = parse_turns(notes)
    assert len(turns) == 2
    assert all(t.speaker == "unknown" for t in turns)
    for turn in turns:
        assert notes[turn.start_char : turn.end_char] == turn.text


def test_ingest_too_short_ready_duplicate_and_binary_validation() -> None:
    short_text = " ".join(["word"] * 40)
    short = ingest_interview(
        participant_id="P01",
        source_type="paste",
        pasted_text=short_text,
    )
    assert short.status == "too_short"
    assert short.word_count == 40

    ready_text = "Participant: " + " ".join(["invoice"] * 155)
    ready = ingest_interview(
        participant_id="P02",
        source_type="text",
        raw_bytes=ready_text.encode("utf-8"),
        original_name="../../transcripts/P02.txt",
    )
    assert ready.status == "ready"
    assert ready.original_name == "P02.txt"
    assert ready.word_count >= 150

    dup = find_duplicate_participant([("P02", ready.scrubbed_text)], ready.scrubbed_text + "   ")
    assert dup == "P02"
    assert find_duplicate_participant([("P02", ready.scrubbed_text)], "Different text") is None

    # Latin-1 fallback warning
    latin = ingest_interview(
        participant_id="P03",
        source_type="md",
        raw_bytes="Participant: Caf\xe9 receipts ".encode("latin-1") + b"word " * 150,
        original_name="notes.md",
    )
    assert latin.status == "ready"
    assert any("latin-1" in w for w in latin.warnings)

    # Binary content & invalid extension rejected
    with pytest.raises(IngestError) as exc_bin:
        ingest_interview(
            participant_id="P04",
            source_type="text",
            raw_bytes=b"%PDF-1.4\x00binary",
            original_name="fake.txt",
        )
    assert exc_bin.value.code == "FILE_TYPE"

    with pytest.raises(IngestError) as exc_ext:
        ingest_interview(
            participant_id="P05",
            source_type="text",
            raw_bytes=b"hello",
            original_name="notes.docx",
        )
    assert exc_ext.value.code == "FILE_TYPE"

    with pytest.raises(IngestError) as exc_big:
        ingest_interview(
            participant_id="P06",
            source_type="text",
            raw_bytes=b"a" * (MAX_TEXT_BYTES + 1),
            original_name="huge.txt",
        )
    assert exc_big.value.code == "FILE_TOO_LARGE"

    assert sanitize_filename("../../dir\\evil?.txt") == "evil_.txt"


def test_normalize_offsets_round_trip() -> None:
    scrubbed = "Participant:   \u201cWe ﬁnd  manual\u2014invoices\n  painful,\u201d  she said."
    norm = normalize_with_map(scrubbed)
    target = normalize_quote("\u201cWe find manual\u2014invoices painful,\u201d")
    start = norm.text.find(target)
    assert start != -1
    orig_start, orig_end = norm.map_span(start, start + len(target))
    sliced = scrubbed[orig_start:orig_end]
    assert normalize_text(sliced) == target
    assert sliced.startswith("We")
    assert sliced.endswith("painful,")
    # Preserve inner apostrophe while stripping paired outer quotes
    assert normalize_quote("'users' invoices'") == "users' invoices"


def test_chunk_turns_preserves_turns_and_caps_tokens() -> None:
    turns = parse_turns(
        "\n".join(
            f"{'Interviewer' if i % 2 == 0 else 'Participant'}: " + ("token " * 120)
            for i in range(30)
        )
    )
    chunks = chunk_turns(turns, max_tokens=DEFAULT_MAX_CHUNK_TOKENS)
    assert len(chunks) > 1
    covered: list[int] = []
    for chunk in chunks:
        assert chunk.estimated_tokens <= DEFAULT_MAX_CHUNK_TOKENS
        assert estimate_tokens(chunk.text) <= DEFAULT_MAX_CHUNK_TOKENS
        covered.extend(chunk.turn_indices)
    assert covered == [t.idx for t in turns]

    # Single oversized turn splits safely without exceeding max_tokens
    huge_turn = parse_turns("Participant: " + ("word " * 3000))
    huge_chunks = chunk_turns(huge_turn, max_tokens=500)
    assert len(huge_chunks) > 1
    assert all(c.estimated_tokens <= 500 for c in huge_chunks)
