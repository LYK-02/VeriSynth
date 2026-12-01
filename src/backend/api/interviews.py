"""Interview ingestion upload, paste, and deletion endpoints."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from src.backend.api.deps import ContainerDep, DbDep, RunDep, rate_limit
from src.backend.db import repositories
from src.backend.db.connection import transaction
from src.backend.pipeline.ingest import (
    MAX_TEXT_BYTES,
    IngestError,
    find_duplicate_participant,
    ingest_interview,
    sanitize_filename,
    validate_participant_label,
)
from src.backend.pipeline.transcribe import (
    ALLOWED_AUDIO_EXTENSIONS,
    MAX_AUDIO_BYTES,
    check_audio_minutes_cap,
    is_audio_enabled,
    validate_audio_bytes,
)
from src.backend.security.validation import ApiDomainError
from starlette.datastructures import UploadFile as StarletteUploadFile

router = APIRouter(tags=["interviews"])

_INGEST_STATUS_BY_CODE = {
    "FILE_TYPE": 415,
    "FILE_TOO_LARGE": 413,
    "VALIDATION_ERROR": 422,
}


def _next_participant_id(existing: Sequence[dict[str, Any]]) -> str:
    used = {str(iv["participant_id"]) for iv in existing}
    idx = 1
    while True:
        candidate = f"P{idx:02d}"
        if candidate not in used:
            return candidate
        idx += 1


def _source_type_from_filename(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".vtt":
        return "vtt"
    if ext == ".md":
        return "md"
    if ext in ALLOWED_AUDIO_EXTENSIONS:
        return "audio"
    return "text"


@router.post(
    "/runs/{run_id}/interviews",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("write"))],
)
async def add_interview(
    run_id: str,
    request: Request,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
) -> dict[str, Any]:
    """Upload a text/vtt/md interview file or JSON paste, scrub locally, and parse turns."""
    if str(run["state"]) != "created":
        raise ApiDomainError(
            "RUN_STARTED",
            "Cannot modify interviews after the run has started.",
            status_code=409,
        )

    existing = repositories.list_interviews(conn, run_id)
    if len(existing) >= container.settings.max_interviews:
        raise ApiDomainError(
            "LIMIT_INTERVIEWS",
            f"Maximum {container.settings.max_interviews} interviews per run.",
            status_code=400,
        )

    content_type = request.headers.get("content-type", "").lower()
    participant_label: str | None = None
    source_type = "paste"
    raw_bytes: bytes | None = None
    pasted_text: str | None = None
    original_name = "pasted_notes.txt"

    if "multipart/form-data" in content_type:
        form = await request.form()
        raw_label = form.get("participant_label")
        if isinstance(raw_label, str) and raw_label.strip():
            participant_label = raw_label
        uploaded = form.get("file")
        if isinstance(uploaded, StarletteUploadFile) or (
            uploaded is not None and hasattr(uploaded, "read") and hasattr(uploaded, "filename")
        ):
            original_name = uploaded.filename or "upload.txt"
            source_type = _source_type_from_filename(original_name)
            max_read = (MAX_AUDIO_BYTES if source_type == "audio" else MAX_TEXT_BYTES) + 1
            chunks: list[bytes] = []
            total_read = 0
            while total_read < max_read:
                chunk = await uploaded.read(min(1_048_576, max_read - total_read))
                if not chunk:
                    break
                chunks.append(chunk)
                total_read += len(chunk)
            raw_bytes = b"".join(chunks)
        else:
            raw_paste = form.get("text") or form.get("pasted_text")
            if isinstance(raw_paste, str):
                pasted_text = raw_paste
    else:
        try:
            body = await request.json()
        except ValueError as exc:
            raise ApiDomainError(
                "VALIDATION_ERROR", "Invalid JSON payload.", status_code=422
            ) from exc
        if not isinstance(body, dict):
            raise ApiDomainError(
                "VALIDATION_ERROR", "JSON body must be an object.", status_code=422
            )
        raw_label = body.get("participant_label")
        if isinstance(raw_label, str) and raw_label.strip():
            participant_label = raw_label
        raw_text = body.get("pasted_text")
        if raw_text is None:
            raw_text = body.get("text")
        if isinstance(raw_text, str):
            pasted_text = raw_text
        if isinstance(body.get("original_name"), str) and body["original_name"].strip():
            original_name = body["original_name"].strip()

    pid = participant_label if participant_label is not None else _next_participant_id(existing)
    if any(str(iv["participant_id"]).lower() == pid.strip().lower() for iv in existing):
        raise ApiDomainError(
            "VALIDATION_ERROR",
            f"Participant label '{pid.strip()}' already exists in this run.",
            status_code=422,
        )

    if source_type == "audio":
        if not is_audio_enabled(container.settings):
            raise ApiDomainError(
                "FILE_TYPE",
                "Audio uploads require GROQ_API_KEY and MODEL_TRANSCRIBE_GROQ.",
                status_code=415,
            )
        try:
            validated_pid = validate_participant_label(pid)
            audio_ext, audio_seconds = validate_audio_bytes(
                raw_bytes or b"",
                filename=original_name,
            )
            check_audio_minutes_cap(
                existing,
                audio_seconds,
                container.settings.max_audio_minutes_per_run,
            )
        except IngestError as exc:
            raise ApiDomainError(
                exc.code,
                exc.message,
                status_code=_INGEST_STATUS_BY_CODE.get(exc.code, 400),
            ) from exc

        interview_id = str(uuid.uuid4())
        safe_name = sanitize_filename(original_name)
        container.stage_audio(run_id, interview_id, audio_ext, raw_bytes or b"")
        try:
            with transaction(conn):
                repositories.add_interview(
                    conn,
                    interview_id=interview_id,
                    run_id=run_id,
                    participant_id=validated_pid,
                    source_type="audio",
                    original_name=safe_name,
                    scrubbed_text="",
                    word_count=0,
                    audio_seconds=audio_seconds,
                    status="pending",
                )
        except Exception:
            container.delete_staged_audio(run_id, interview_id)
            raise

        return {
            "interview_id": interview_id,
            "participant_id": validated_pid,
            "word_count": 0,
            "status": "pending",
            "warnings": [],
        }

    scrub_names = container.get_scrub_names(run_id)
    try:
        ingested = ingest_interview(
            participant_id=pid,
            source_type=source_type,
            raw_bytes=raw_bytes,
            pasted_text=pasted_text,
            original_name=original_name,
            names_to_scrub=scrub_names,
        )
    except IngestError as exc:
        raise ApiDomainError(
            exc.code,
            exc.message,
            status_code=_INGEST_STATUS_BY_CODE.get(exc.code, 400),
        ) from exc

    warnings = list(ingested.warnings)
    dup_pid = find_duplicate_participant(
        [(str(iv["participant_id"]), str(iv["scrubbed_text"])) for iv in existing],
        ingested.scrubbed_text,
    )
    if dup_pid is not None:
        warnings.append(f"Duplicate interview content matches {dup_pid}.")

    interview_id = str(uuid.uuid4())
    with transaction(conn):
        repositories.add_interview(
            conn,
            interview_id=interview_id,
            run_id=run_id,
            participant_id=ingested.participant_id,
            source_type=ingested.source_type,
            original_name=ingested.original_name,
            scrubbed_text=ingested.scrubbed_text,
            word_count=ingested.word_count,
            status=ingested.status,
        )
        repositories.add_turns(
            conn,
            interview_id,
            [
                {
                    "id": str(uuid.uuid4()),
                    "idx": turn.idx,
                    "speaker": turn.speaker,
                    "text": turn.text,
                    "start_char": turn.start_char,
                    "end_char": turn.end_char,
                }
                for turn in ingested.turns
            ],
        )

    return {
        "interview_id": interview_id,
        "participant_id": ingested.participant_id,
        "word_count": ingested.word_count,
        "status": ingested.status,
        "warnings": warnings,
    }


@router.delete(
    "/runs/{run_id}/interviews/{interview_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(rate_limit("write"))],
)
def delete_interview(
    run_id: str,
    interview_id: str,
    run: RunDep,
    container: ContainerDep,
    conn: DbDep,
) -> Response:
    """Remove an uploaded interview before the pipeline starts."""
    if str(run["state"]) != "created":
        raise ApiDomainError(
            "RUN_STARTED",
            "Cannot remove interviews after the run has started.",
            status_code=409,
        )
    deleted = repositories.delete_interview(conn, run_id, interview_id)
    container.delete_staged_audio(run_id, interview_id)
    if not deleted:
        raise ApiDomainError("RUN_NOT_FOUND", "Interview not found.", status_code=404)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
