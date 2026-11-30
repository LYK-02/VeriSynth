"""Stage 5: Deterministic quote verification — pure functions plus DB wrapper.

No LLM, no I/O in the core functions. Verified iff the normalized quote
is an exact substring within a single interviewee turn of the same participant
(or any turn when the transcript has no speaker labels). Offsets map back to
scrubbed_text via the position map from normalize.py.

See: VALIDATION_RULES.md, FEATURE_WHY_WHAT_HOW.md (F6).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass

from src.backend.db import repositories
from src.backend.db.connection import transaction
from src.backend.pipeline.ingest import ParsedTurn, parse_turns
from src.backend.util.normalize import normalize_quote, normalize_with_map

MIN_QUOTE_WORDS = 5
MAX_QUOTE_WORDS = 60


@dataclass(frozen=True)
class VerifyResult:
    """Outcome for a single claim after deterministic verification."""

    claim_id: str
    verified: int
    verify_reason: str
    start_char: int | None
    end_char: int | None


@dataclass(frozen=True)
class VerifyStageResult:
    """Summary of one full verification pass."""

    total_claims: int
    verified_ok: int
    rejected_not_found: int
    rejected_wrong_speaker: int
    rejected_too_short: int
    rejected_too_long: int


def count_words(text: str) -> int:
    """Count whitespace-delimited words consistently with ingestion checks."""
    return len(text.split())


def _resolve_turn_slice(scrubbed_text: str, turn: ParsedTurn) -> tuple[str, int]:
    """Return raw turn text and its start offset within scrubbed_text."""
    if 0 <= turn.start_char < turn.end_char <= len(scrubbed_text):
        return scrubbed_text[turn.start_char : turn.end_char], turn.start_char
    return turn.text, 0


def _find_quote_in_turns(
    quote_norm: str,
    scrubbed_text: str,
    turns: Sequence[ParsedTurn],
    allowed_speakers: set[str],
) -> tuple[int, int] | None:
    """Search single turns with an allowed speaker for an exact normalized match.

    Searching turn-by-turn guarantees quotes spanning two turns are rejected
    and avoids false offsets when an interviewer turn echoes a short phrase.
    """
    for turn in turns:
        if turn.speaker not in allowed_speakers:
            continue
        turn_slice, base_offset = _resolve_turn_slice(scrubbed_text, turn)
        if not turn_slice:
            continue
        turn_norm = normalize_with_map(turn_slice)
        pos = turn_norm.text.find(quote_norm)
        if pos >= 0:
            local_start, local_end = turn_norm.map_span(pos, pos + len(quote_norm))
            return base_offset + local_start, base_offset + local_end
    return None


def verify_claim(
    *,
    claim_id: str,
    quote: str,
    participant_id: str,
    scrubbed_text: str,
    turns: Sequence[ParsedTurn],
    interview_participant_id: str | None = None,
) -> VerifyResult:
    """Deterministically verify one claim quote against scrubbed_text.

    Verified (verified=1, verify_reason="ok") only when:
    1. Normalized quote contains 5..60 words (else "too_short" / "too_long").
    2. If interview_participant_id is supplied, participant_id matches it.
    3. Normalized quote is an exact substring within one turn whose speaker is
       "interviewee" (or "unknown" when the transcript has no speaker labels).
    4. Otherwise returns "wrong_speaker" if found in a non-interviewee turn,
       or "not_found" when absent (fake, paraphrase, cross-turn, wrong person).
    """
    quote_norm = normalize_quote(quote)
    word_count = count_words(quote_norm)
    if word_count < MIN_QUOTE_WORDS:
        return VerifyResult(claim_id, 0, "too_short", None, None)
    if word_count > MAX_QUOTE_WORDS:
        return VerifyResult(claim_id, 0, "too_long", None, None)

    if interview_participant_id is not None and participant_id != interview_participant_id:
        return VerifyResult(claim_id, 0, "not_found", None, None)

    if not turns:
        return VerifyResult(claim_id, 0, "not_found", None, None)

    has_labels = any(turn.speaker != "unknown" for turn in turns)
    allowed_speakers = {"interviewee"} if has_labels else {"unknown"}

    matched_span = _find_quote_in_turns(quote_norm, scrubbed_text, turns, allowed_speakers)
    if matched_span is not None:
        return VerifyResult(claim_id, 1, "ok", matched_span[0], matched_span[1])

    disallowed_speakers = {"interviewer", "interviewee", "unknown"} - allowed_speakers
    if _find_quote_in_turns(quote_norm, scrubbed_text, turns, disallowed_speakers) is not None:
        return VerifyResult(claim_id, 0, "wrong_speaker", None, None)

    return VerifyResult(claim_id, 0, "not_found", None, None)


def _load_turns(conn: sqlite3.Connection, interview: dict[str, object]) -> list[ParsedTurn]:
    """Load persisted speaker turns or fall back to deterministic parsing."""
    rows = repositories.list_turns(conn, str(interview["id"]))
    if rows:
        return [
            ParsedTurn(
                idx=int(row["idx"]),
                speaker=str(row["speaker"]),
                text=str(row["text"]),
                start_char=int(row["start_char"]),
                end_char=int(row["end_char"]),
            )
            for row in rows
        ]
    return parse_turns(
        str(interview["scrubbed_text"]),
        source_type=str(interview["source_type"]),
    )


def run_verify_stage(conn: sqlite3.Connection, run_id: str) -> VerifyStageResult:
    """Verify all claims for run_id via pure checks and persist outcomes.

    No LLM calls and no counting logic (counting stays in repositories).
    """
    claims = repositories.list_claims(conn, run_id)
    interviews = {str(iv["id"]): iv for iv in repositories.list_interviews(conn, run_id)}
    turns_cache = {iid: _load_turns(conn, iv) for iid, iv in interviews.items()}

    counts = {
        "ok": 0,
        "not_found": 0,
        "wrong_speaker": 0,
        "too_short": 0,
        "too_long": 0,
    }

    with transaction(conn):
        for claim in claims:
            claim_id = str(claim["id"])
            interview = interviews.get(str(claim["interview_id"]))
            if interview is None:
                result = VerifyResult(claim_id, 0, "not_found", None, None)
            else:
                result = verify_claim(
                    claim_id=claim_id,
                    quote=str(claim["quote"]),
                    participant_id=str(claim["participant_id"]),
                    scrubbed_text=str(interview["scrubbed_text"]),
                    turns=turns_cache[str(interview["id"])],
                    interview_participant_id=str(interview["participant_id"]),
                )

            repositories.update_claim_verification(
                conn,
                result.claim_id,
                verified=result.verified,
                verify_reason=result.verify_reason,
                start_char=result.start_char,
                end_char=result.end_char,
            )
            counts[result.verify_reason] += 1

        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="verify",
            level="info",
            message=(
                f"Verification complete: {counts['ok']} ok, "
                f"{counts['not_found']} not_found, "
                f"{counts['wrong_speaker']} wrong_speaker, "
                f"{counts['too_short']} too_short, "
                f"{counts['too_long']} too_long."
            ),
        )

    return VerifyStageResult(
        total_claims=len(claims),
        verified_ok=counts["ok"],
        rejected_not_found=counts["not_found"],
        rejected_wrong_speaker=counts["wrong_speaker"],
        rejected_too_short=counts["too_short"],
        rejected_too_long=counts["too_long"],
    )
