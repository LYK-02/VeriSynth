"""Resumable pipeline stage runner and bounded in-process worker (max 3 concurrent)."""

from __future__ import annotations

import sqlite3
import threading
import uuid
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection, transaction
from src.backend.llm.base import ProviderError, ProviderUnavailableError
from src.backend.llm.router import ProviderRouter
from src.backend.pipeline.audit import AuditStageResult, run_audit_stage
from src.backend.pipeline.cluster import ClusterStageResult, run_cluster_stage
from src.backend.pipeline.extract import run_extract_stage
from src.backend.pipeline.ingest import IngestError, parse_turns
from src.backend.pipeline.transcribe import (
    default_audio_dir,
    delete_run_audio_dir,
    run_transcribe_stage,
)
from src.backend.pipeline.verify import run_verify_stage
from src.backend.util.logging import get_logger, log_structured

PIPELINE_STAGES: tuple[str, ...] = (
    "ingest",
    "scrub",
    "transcribe",
    "extract",
    "verify",
    "cluster",
)

STAGE_TO_STATE: dict[str, str] = {
    "ingest": "ingesting",
    "scrub": "scrubbing",
    "transcribe": "transcribing",
    "extract": "extracting",
    "verify": "verifying",
    "cluster": "clustering",
}

IN_PROGRESS_STATE_TO_STAGE: dict[str, str] = {
    state: stage for stage, state in STAGE_TO_STATE.items()
}

DEFAULT_MAX_CONCURRENT_RUNS = 3
MIN_READY_INTERVIEWS = 5


class PipelineStageError(Exception):
    """Domain error with ERROR_HANDLING.md error code and retryability flag."""

    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


@dataclass(frozen=True)
class PipelineResult:
    """Result returned once a pipeline run reaches awaiting_review."""

    run_id: str
    final_state: str
    stages_executed: tuple[str, ...]
    cluster_result: ClusterStageResult
    audit_result: AuditStageResult


def mark_interrupted_runs(conn: sqlite3.Connection) -> list[str]:
    """Convert any in-progress runs (e.g. after server restart) into failed_retryable."""
    placeholders = ",".join("?" for _ in IN_PROGRESS_STATE_TO_STAGE)
    rows = conn.execute(
        f"SELECT id, state FROM runs WHERE state IN ({placeholders})",
        tuple(IN_PROGRESS_STATE_TO_STAGE.keys()),
    ).fetchall()

    interrupted_ids: list[str] = []
    with transaction(conn):
        for row in rows:
            run_id = str(row["id"])
            stage = IN_PROGRESS_STATE_TO_STAGE[str(row["state"])]
            repositories.update_run_state(
                conn,
                run_id,
                "failed_retryable",
                failed_stage=stage,
                error_code="INTERRUPTED",
            )
            repositories.add_run_event(
                conn,
                run_id=run_id,
                stage=stage,
                level="warning",
                message=f"Run interrupted during stage '{stage}'; marked retryable.",
            )
            interrupted_ids.append(run_id)
    return interrupted_ids


def _resolve_start_index(run: Mapping[str, Any]) -> int:
    state = str(run["state"])
    if state == "created":
        return 0
    if state == "failed_retryable":
        failed_stage = run.get("failed_stage")
        if isinstance(failed_stage, str) and failed_stage in PIPELINE_STAGES:
            return PIPELINE_STAGES.index(failed_stage)
        raise PipelineStageError(
            "NOT_RETRYABLE",
            "Run has no valid failed_stage to resume.",
            retryable=False,
        )
    if state == "failed_final":
        raise PipelineStageError(
            "NOT_RETRYABLE",
            "Run is in failed_final state and cannot be retried.",
            retryable=False,
        )
    raise PipelineStageError(
        "ALREADY_STARTED",
        f"Run is already in state '{state}'.",
        retryable=False,
    )


def _run_ingest_stage(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    min_ready_interviews: int,
) -> None:
    interviews = repositories.list_interviews(conn, run_id)
    if not interviews:
        raise PipelineStageError(
            "NOT_ENOUGH_INTERVIEWS",
            f"Need at least {min_ready_interviews} interviews to start.",
            retryable=False,
        )
    ready_count = sum(1 for iv in interviews if iv["status"] == "ready")
    has_pending_audio = any(
        iv["source_type"] == "audio" and iv["status"] == "pending" for iv in interviews
    )
    if ready_count < min_ready_interviews and not has_pending_audio:
        raise PipelineStageError(
            "NOT_ENOUGH_INTERVIEWS",
            f"Need at least {min_ready_interviews} ready interviews (found {ready_count}).",
            retryable=False,
        )
    repositories.add_run_event(
        conn,
        run_id=run_id,
        stage="ingest",
        level="info",
        message=f"Validated {len(interviews)} interview(s) ({ready_count} ready).",
    )


def _run_scrub_stage(conn: sqlite3.Connection, run_id: str) -> None:
    interviews = repositories.list_interviews(conn, run_id)
    ensured_turns = 0
    with transaction(conn):
        for iv in interviews:
            iid = str(iv["id"])
            if iv["status"] not in ("ready", "too_short"):
                continue
            existing_turns = repositories.list_turns(conn, iid)
            if not existing_turns and str(iv["scrubbed_text"]).strip():
                parsed = parse_turns(
                    str(iv["scrubbed_text"]),
                    source_type=str(iv["source_type"]),
                )
                if parsed:
                    repositories.add_turns(
                        conn,
                        iid,
                        [
                            {
                                "id": str(uuid.uuid4()),
                                "idx": turn.idx,
                                "speaker": turn.speaker,
                                "text": turn.text,
                                "start_char": turn.start_char,
                                "end_char": turn.end_char,
                            }
                            for turn in parsed
                        ],
                    )
                    ensured_turns += len(parsed)
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="scrub",
            level="info",
            message=f"Verified PII-scrubbed transcripts and speaker turns ({ensured_turns} added).",
        )


def _has_pending_audio(conn: sqlite3.Connection, run_id: str) -> bool:
    interviews = repositories.list_interviews(conn, run_id)
    return any(iv["source_type"] == "audio" and iv["status"] == "pending" for iv in interviews)


def _fail_run(
    conn: sqlite3.Connection,
    run_id: str,
    *,
    stage: str,
    error_code: str,
    retryable: bool,
    logger_extra: str,
) -> None:
    next_state = "failed_retryable" if retryable else "failed_final"
    with transaction(conn):
        repositories.update_run_state(
            conn,
            run_id,
            next_state,
            failed_stage=stage,
            error_code=error_code,
        )
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage=stage,
            level="error",
            message=f"Stage '{stage}' failed ({error_code}).",
        )
    log_structured(
        get_logger("verisynth.pipeline"),
        level="error",
        event="pipeline_stage_failed",
        run_id=run_id,
        stage=stage,
        error_code=error_code,
        detail=logger_extra,
    )


def run_pipeline(
    conn: sqlite3.Connection,
    settings: Settings,
    run_id: str,
    *,
    router: ProviderRouter | None = None,
    min_ready_interviews: int = MIN_READY_INTERVIEWS,
    on_stage_transition: Callable[[str, str], None] | None = None,
    audio_dir: Path | None = None,
    names_to_scrub: Sequence[str] = (),
    on_transcribe_done: Callable[[str], None] | None = None,
) -> PipelineResult:
    """Execute pipeline stages sequentially, persisting run state after each stage."""
    run = repositories.get_run(conn, run_id)
    if run is None:
        raise PipelineStageError("RUN_NOT_FOUND", f"Run '{run_id}' not found.", retryable=False)

    resolved_audio_dir = audio_dir or default_audio_dir()
    start_index = _resolve_start_index(run)
    active_router = router or ProviderRouter(settings, conn=conn, run_id=run_id)
    executed: list[str] = []
    cluster_result: ClusterStageResult | None = None
    audit_result: AuditStageResult | None = None

    for stage in PIPELINE_STAGES[start_index:]:
        if stage == "transcribe" and not _has_pending_audio(conn, run_id):
            if on_transcribe_done is not None:
                on_transcribe_done(run_id)
            continue

        new_state = STAGE_TO_STATE[stage]
        repositories.update_run_state(conn, run_id, new_state, failed_stage=None, error_code=None)
        if on_stage_transition is not None:
            on_stage_transition(stage, new_state)

        try:
            if stage == "ingest":
                _run_ingest_stage(conn, run_id, min_ready_interviews=min_ready_interviews)
            elif stage == "scrub":
                _run_scrub_stage(conn, run_id)
            elif stage == "transcribe":
                run_transcribe_stage(
                    conn,
                    active_router,
                    run_id,
                    audio_dir=resolved_audio_dir,
                    names_to_scrub=names_to_scrub,
                    min_ready_interviews=min_ready_interviews,
                )
                if on_transcribe_done is not None:
                    on_transcribe_done(run_id)
            elif stage == "extract":
                extract_res = run_extract_stage(conn, active_router, run_id)
                if (
                    extract_res.chunks_processed > 0
                    and extract_res.failed_chunks == extract_res.chunks_processed
                ):
                    raise ProviderUnavailableError(
                        "All extraction chunks failed because providers are unavailable."
                    )
            elif stage == "verify":
                run_verify_stage(conn, run_id)
            elif stage == "cluster":
                cluster_result = run_cluster_stage(conn, active_router, run_id)
                audit_result = run_audit_stage(conn, run_id)

            executed.append(stage)
        except ProviderError as exc:
            _fail_run(
                conn,
                run_id,
                stage=stage,
                error_code=exc.code,
                retryable=exc.retryable,
                logger_extra=type(exc).__name__,
            )
            raise
        except IngestError as exc:
            if stage == "transcribe":
                delete_run_audio_dir(resolved_audio_dir, run_id)
                if on_transcribe_done is not None:
                    on_transcribe_done(run_id)
            _fail_run(
                conn,
                run_id,
                stage=stage,
                error_code=exc.code,
                retryable=False,
                logger_extra=type(exc).__name__,
            )
            raise
        except PipelineStageError as exc:
            if stage == "transcribe" and not exc.retryable:
                delete_run_audio_dir(resolved_audio_dir, run_id)
                if on_transcribe_done is not None:
                    on_transcribe_done(run_id)
            _fail_run(
                conn,
                run_id,
                stage=stage,
                error_code=exc.code,
                retryable=exc.retryable,
                logger_extra=type(exc).__name__,
            )
            raise
        except Exception as exc:
            _fail_run(
                conn,
                run_id,
                stage=stage,
                error_code="INTERNAL",
                retryable=True,
                logger_extra=type(exc).__name__,
            )
            raise

    if cluster_result is None or audit_result is None:
        audit_result = run_audit_stage(conn, run_id)
        cluster_result = ClusterStageResult(
            themes_created=len(audit_result.themes),
            claims_assigned=audit_result.verified_claims,
            orphan_claims=0,
            dropped_unknown_claim_ids=0,
            duplicate_claim_assignments=0,
            theme_counts=audit_result.themes,
        )

    repositories.update_run_state(
        conn,
        run_id,
        "awaiting_review",
        failed_stage=None,
        error_code=None,
    )
    repositories.add_run_event(
        conn,
        run_id=run_id,
        stage="cluster",
        level="info",
        message="Pipeline complete; run is awaiting_review.",
    )
    if on_stage_transition is not None:
        on_stage_transition("complete", "awaiting_review")

    return PipelineResult(
        run_id=run_id,
        final_state="awaiting_review",
        stages_executed=tuple(executed),
        cluster_result=cluster_result,
        audit_result=audit_result,
    )


class PipelineWorker:
    """Single in-process worker coordinating pipeline runs with max 3 concurrent jobs."""

    def __init__(
        self,
        db_path: str | Path,
        settings: Settings,
        *,
        max_concurrent: int = DEFAULT_MAX_CONCURRENT_RUNS,
        router_factory: Callable[[sqlite3.Connection, str], ProviderRouter] | None = None,
        min_ready_interviews: int = MIN_READY_INTERVIEWS,
        audio_dir: Path | None = None,
        names_to_scrub_lookup: Callable[[str], Sequence[str]] | None = None,
        on_transcribe_done: Callable[[str], None] | None = None,
    ) -> None:
        if max_concurrent <= 0:
            raise ValueError("max_concurrent must be positive")
        self._db_path = Path(db_path)
        self._settings = settings
        self._max_concurrent = max_concurrent
        self._router_factory = router_factory
        self._min_ready_interviews = min_ready_interviews
        self._audio_dir = audio_dir or default_audio_dir()
        self._names_to_scrub_lookup = names_to_scrub_lookup
        self._on_transcribe_done = on_transcribe_done
        self._executor = ThreadPoolExecutor(
            max_workers=max_concurrent,
            thread_name_prefix="verisynth-pipeline",
        )
        self._lock = threading.Lock()
        self._active: set[str] = set()
        self._queued: set[str] = set()
        self._futures: dict[str, Future[PipelineResult]] = {}
        self.peak_active = 0

    def __enter__(self) -> PipelineWorker:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.shutdown(wait=True)

    @property
    def max_concurrent(self) -> int:
        return self._max_concurrent

    @property
    def active_count(self) -> int:
        with self._lock:
            return len(self._active)

    @property
    def queued_count(self) -> int:
        with self._lock:
            return len(self._queued)

    def submit(self, run_id: str) -> Future[PipelineResult]:
        """Queue a run on the bounded in-process worker pool (queues beyond cap)."""
        with self._lock:
            if run_id in self._active or run_id in self._queued:
                raise PipelineStageError(
                    "ALREADY_STARTED",
                    f"Run '{run_id}' is already queued or running.",
                    retryable=False,
                )
            existing = self._futures.get(run_id)
            if existing is not None and not existing.done():
                raise PipelineStageError(
                    "ALREADY_STARTED",
                    f"Run '{run_id}' is already running.",
                    retryable=False,
                )
            self._queued.add(run_id)
            future = self._executor.submit(self._run_in_worker, run_id)
            self._futures[run_id] = future
            return future

    def _run_in_worker(self, run_id: str) -> PipelineResult:
        with self._lock:
            self._queued.discard(run_id)
            self._active.add(run_id)
            if len(self._active) > self.peak_active:
                self.peak_active = len(self._active)

        conn = get_connection(self._db_path)
        try:
            router = (
                self._router_factory(conn, run_id)
                if self._router_factory is not None
                else ProviderRouter(self._settings, conn=conn, run_id=run_id)
            )
            return run_pipeline(
                conn,
                self._settings,
                run_id,
                router=router,
                min_ready_interviews=self._min_ready_interviews,
                audio_dir=self._audio_dir,
                names_to_scrub=(
                    self._names_to_scrub_lookup(run_id)
                    if self._names_to_scrub_lookup is not None
                    else ()
                ),
                on_transcribe_done=self._on_transcribe_done,
            )
        finally:
            conn.close()
            with self._lock:
                self._active.discard(run_id)

    def wait(self, run_id: str, *, timeout: float | None = None) -> PipelineResult:
        """Wait for a submitted run to complete and return its PipelineResult."""
        with self._lock:
            future = self._futures.get(run_id)
        if future is None:
            raise KeyError(f"Run '{run_id}' has not been submitted to this worker.")
        return future.result(timeout=timeout)

    def shutdown(self, *, wait: bool = True) -> None:
        """Shut down the worker thread pool gracefully."""
        self._executor.shutdown(wait=wait)
