"""Stage 4: Claim extraction over chunked scrubbed interviews (no counting or verification)."""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.backend.db import repositories
from src.backend.llm.base import ProviderUnavailableError
from src.backend.llm.router import ProviderRouter
from src.backend.llm.schemas import ExtractClaimsResponse
from src.backend.pipeline.ingest import ParsedTurn, parse_turns
from src.backend.util.chunking import DEFAULT_MAX_CHUNK_TOKENS, chunk_turns

EXTRACT_PROMPT_PATH = Path(__file__).resolve().parent.parent / "llm" / "prompts" / "extract.md"


@dataclass(frozen=True)
class ExtractStageResult:
    """Summary counts for one execution of the extraction stage."""

    claims_inserted: int
    dropped_unknown_participants: int
    chunks_processed: int
    failed_chunks: int


def load_extract_prompt() -> str:
    """Read the versioned extraction system prompt from llm/prompts/extract.md."""
    return EXTRACT_PROMPT_PATH.read_text(encoding="utf-8")


def build_extract_user_prompt(
    *,
    participant_id: str,
    hypotheses: Sequence[Mapping[str, Any]],
    chunk_text: str,
) -> str:
    """Build delimited user prompt treating transcript text strictly as untrusted data."""
    hyp_lines = [f"- h{h['idx']}: {h['text']}" for h in hypotheses] or ["- (none)"]
    hyp_block = "\n".join(hyp_lines)
    return (
        f"Valid participant_id for this transcript: {participant_id}\n"
        f"Hypotheses:\n{hyp_block}\n\n"
        f"<<<BEGIN_TRANSCRIPT_DATA participant_id={participant_id}>>>\n"
        f"{chunk_text}\n"
        f"<<<END_TRANSCRIPT_DATA>>>"
    )


def resolve_hypothesis_id(
    hypothesis_ref: str | None,
    hypotheses: Sequence[Mapping[str, Any]],
) -> str | None:
    """Resolve an LLM hypothesis reference ('h1', '1', or UUID) to hypotheses.id or None."""
    if not hypothesis_ref:
        return None
    ref = hypothesis_ref.strip()
    ref_low = ref.lower()
    for hyp in hypotheses:
        if ref == hyp["id"]:
            return str(hyp["id"])
        idx = int(hyp["idx"])
        if ref_low in {f"h{idx}", str(idx)}:
            return str(hyp["id"])
    return None


def _load_turns_for_interview(
    conn: sqlite3.Connection,
    interview: Mapping[str, Any],
) -> list[ParsedTurn]:
    rows = repositories.list_turns(conn, str(interview["id"]))
    if rows:
        return [
            ParsedTurn(
                idx=int(r["idx"]),
                speaker=str(r["speaker"]),
                text=str(r["text"]),
                start_char=int(r["start_char"]),
                end_char=int(r["end_char"]),
            )
            for r in rows
        ]
    return parse_turns(str(interview["scrubbed_text"]), source_type=str(interview["source_type"]))


def run_extract_stage(
    conn: sqlite3.Connection,
    router: ProviderRouter,
    run_id: str,
    *,
    max_chunk_tokens: int = DEFAULT_MAX_CHUNK_TOKENS,
) -> ExtractStageResult:
    """Run idempotent claim extraction over ready interviews and persist unverified claims."""
    repositories.delete_claims_for_run(conn, run_id)

    interviews = repositories.list_interviews(conn, run_id)
    ready_interviews = [iv for iv in interviews if iv["status"] == "ready"]
    valid_participant_ids = {str(iv["participant_id"]) for iv in ready_interviews}
    hypotheses = repositories.list_hypotheses(conn, run_id)
    system_prompt = load_extract_prompt()

    claims_inserted = 0
    dropped_unknown = 0
    chunks_processed = 0
    failed_chunks = 0

    for interview in ready_interviews:
        pid = str(interview["participant_id"])
        turns = _load_turns_for_interview(conn, interview)
        chunks = chunk_turns(turns, max_tokens=max_chunk_tokens)
        total_chunks = len(chunks)

        for chunk in chunks:
            chunks_processed += 1
            repositories.add_run_event(
                conn,
                run_id=run_id,
                stage="extract",
                level="info",
                message=f"Extracting claims: {pid} chunk {chunk.chunk_idx + 1} of {total_chunks}",
            )
            user_prompt = build_extract_user_prompt(
                participant_id=pid,
                hypotheses=hypotheses,
                chunk_text=chunk.text,
            )
            try:
                parsed, _meta = router.complete_json(
                    "extract", system_prompt, user_prompt, ExtractClaimsResponse
                )
            except ProviderUnavailableError as exc:
                failed_chunks += 1
                repositories.add_run_event(
                    conn,
                    run_id=run_id,
                    stage="extract",
                    level="error",
                    message=(f"Chunk {chunk.chunk_idx + 1} failed for {pid} ({exc.code})."),
                )
                continue

            to_insert: list[dict[str, Any]] = []
            dropped_in_chunk = 0
            for item in parsed.claims:
                if item.participant_id != pid or item.participant_id not in valid_participant_ids:
                    dropped_unknown += 1
                    dropped_in_chunk += 1
                    continue
                to_insert.append(
                    {
                        "id": str(uuid.uuid4()),
                        "run_id": run_id,
                        "interview_id": str(interview["id"]),
                        "participant_id": item.participant_id,
                        "claim_type": item.claim_type,
                        "summary": item.summary,
                        "quote": item.quote,
                        "start_char": None,
                        "end_char": None,
                        "verified": 0,
                        "verify_reason": None,
                        "hypothesis_id": resolve_hypothesis_id(item.hypothesis_ref, hypotheses),
                        "stance": item.stance,
                    }
                )

            if dropped_in_chunk:
                repositories.add_run_event(
                    conn,
                    run_id=run_id,
                    stage="extract",
                    level="warning",
                    message=(
                        f"Dropped {dropped_in_chunk} claim(s) with unknown participant_id "
                        f"in {pid} chunk {chunk.chunk_idx + 1}."
                    ),
                )
            if to_insert:
                repositories.insert_claims(conn, to_insert)
                claims_inserted += len(to_insert)

    return ExtractStageResult(
        claims_inserted=claims_inserted,
        dropped_unknown_participants=dropped_unknown,
        chunks_processed=chunks_processed,
        failed_chunks=failed_chunks,
    )
