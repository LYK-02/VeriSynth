"""Stage 4: Claim extraction over chunked scrubbed interviews (no counting or verification)."""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import nullcontext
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
MAX_EXTRACT_WORKERS = 4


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


@dataclass(frozen=True)
class _ChunkJob:
    """Single interview chunk queued for LLM claim extraction."""

    interview: Mapping[str, Any]
    pid: str
    chunk_text: str
    chunk_idx: int
    total_chunks: int


@dataclass(frozen=True)
class _ChunkResult:
    """Outcome from extracting claims for a single chunk."""

    job: _ChunkJob
    parsed: ExtractClaimsResponse | None
    error: str | None
    provider: str | None = None
    detail: str | None = None


def _build_chunk_jobs(
    conn: sqlite3.Connection,
    ready_interviews: Sequence[Mapping[str, Any]],
    *,
    max_chunk_tokens: int,
) -> list[_ChunkJob]:
    jobs: list[_ChunkJob] = []
    for interview in ready_interviews:
        pid = str(interview["participant_id"])
        turns = _load_turns_for_interview(conn, interview)
        chunks = chunk_turns(turns, max_tokens=max_chunk_tokens)
        total = len(chunks)
        for chunk in chunks:
            jobs.append(
                _ChunkJob(
                    interview=interview,
                    pid=pid,
                    chunk_text=chunk.text,
                    chunk_idx=chunk.chunk_idx,
                    total_chunks=total,
                )
            )
    return jobs


def _persist_chunk_result(
    conn: sqlite3.Connection,
    *,
    run_id: str,
    res: _ChunkResult,
    valid_participant_ids: set[str],
    hypotheses: Sequence[Mapping[str, Any]],
) -> tuple[int, int, int]:
    """Persist chunk event and extracted claims; return (inserted, dropped_unknown, failed)."""
    job = res.job
    if res.error is not None or res.parsed is None:
        err_code = res.error or "PROVIDER_UNAVAILABLE"
        detail_suffix = f": {res.detail[:140]}" if res.detail else ""
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="extract",
            level="error",
            message=f"Chunk {job.chunk_idx + 1} failed for {job.pid} ({err_code}){detail_suffix}",
            provider=res.provider,
        )
        return 0, 0, 1

    repositories.add_run_event(
        conn,
        run_id=run_id,
        stage="extract",
        level="info",
        message=f"Extracting claims: {job.pid} chunk {job.chunk_idx + 1} of {job.total_chunks}",
        provider=res.provider,
    )

    to_insert: list[dict[str, Any]] = []
    dropped_in_chunk = 0
    for item in res.parsed.claims:
        if item.participant_id != job.pid or item.participant_id not in valid_participant_ids:
            dropped_in_chunk += 1
            continue
        to_insert.append(
            {
                "id": str(uuid.uuid4()),
                "run_id": run_id,
                "interview_id": str(job.interview["id"]),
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
                f"in {job.pid} chunk {job.chunk_idx + 1}."
            ),
        )
    if to_insert:
        repositories.insert_claims(conn, to_insert)
    return len(to_insert), dropped_in_chunk, 0


def run_extract_stage(
    conn: sqlite3.Connection,
    router: ProviderRouter,
    run_id: str,
    *,
    max_chunk_tokens: int = DEFAULT_MAX_CHUNK_TOKENS,
    max_workers: int = MAX_EXTRACT_WORKERS,
) -> ExtractStageResult:
    """Run idempotent claim extraction over ready interviews and persist unverified claims.

    Uses a bounded thread pool (``max_workers``) to call the LLM concurrently across
    chunks while serializing shared SQLite writes under ``router.db_lock``.
    """
    db_lock = getattr(router, "db_lock", None)
    lock_ctx = db_lock if db_lock is not None else nullcontext()

    with lock_ctx:
        repositories.delete_claims_for_run(conn, run_id)
        interviews = repositories.list_interviews(conn, run_id)
        ready_interviews = [iv for iv in interviews if iv["status"] == "ready"]
        valid_participant_ids = {str(iv["participant_id"]) for iv in ready_interviews}
        hypotheses = repositories.list_hypotheses(conn, run_id)
        jobs = _build_chunk_jobs(conn, ready_interviews, max_chunk_tokens=max_chunk_tokens)

    if not jobs:
        return ExtractStageResult(
            claims_inserted=0,
            dropped_unknown_participants=0,
            chunks_processed=0,
            failed_chunks=0,
        )

    system_prompt = load_extract_prompt()
    claims_inserted = 0
    dropped_unknown = 0
    chunks_processed = 0
    failed_chunks = 0

    def _extract_one(job: _ChunkJob) -> _ChunkResult:
        user_prompt = build_extract_user_prompt(
            participant_id=job.pid,
            hypotheses=hypotheses,
            chunk_text=job.chunk_text,
        )
        try:
            parsed, meta = router.complete_json(
                "extract", system_prompt, user_prompt, ExtractClaimsResponse
            )
            return _ChunkResult(job=job, parsed=parsed, error=None, provider=meta.provider)
        except ProviderUnavailableError as exc:
            return _ChunkResult(
                job=job,
                parsed=None,
                error=exc.code,
                provider=getattr(exc, "provider", None),
                detail=exc.message,
            )

    def _consume_result(res: _ChunkResult) -> None:
        nonlocal claims_inserted, dropped_unknown, chunks_processed, failed_chunks
        chunks_processed += 1
        with lock_ctx:
            ins, drp, fld = _persist_chunk_result(
                conn,
                run_id=run_id,
                res=res,
                valid_participant_ids=valid_participant_ids,
                hypotheses=hypotheses,
            )
        claims_inserted += ins
        dropped_unknown += drp
        failed_chunks += fld

    effective_workers = max(1, min(max_workers, len(jobs)))
    if effective_workers == 1:
        for job in jobs:
            _consume_result(_extract_one(job))
    else:
        with ThreadPoolExecutor(
            max_workers=effective_workers, thread_name_prefix="extract"
        ) as pool:
            futures = [pool.submit(_extract_one, job) for job in jobs]
            for future in as_completed(futures):
                _consume_result(future.result())

    return ExtractStageResult(
        claims_inserted=claims_inserted,
        dropped_unknown_participants=dropped_unknown,
        chunks_processed=chunks_processed,
        failed_chunks=failed_chunks,
    )
