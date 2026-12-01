"""Stage 3: Audio validation, safe ephemeral staging, Groq Whisper transcription, and scrubbing."""

from __future__ import annotations

import io
import re
import shutil
import sqlite3
import struct
import tempfile
import uuid
import wave
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.db.connection import transaction
from src.backend.llm.base import ProviderInvalidResponseError
from src.backend.llm.router import ProviderRouter
from src.backend.pipeline.ingest import MIN_READY_WORDS, IngestError, parse_turns
from src.backend.pipeline.scrub import scrub_text
from src.backend.util.logging import get_logger, log_structured

ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a"}
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB Groq Whisper free-tier limit

_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")

_MP3_BITRATES_V1_L3 = (
    0,
    32,
    40,
    48,
    56,
    64,
    80,
    96,
    112,
    128,
    160,
    192,
    224,
    256,
    320,
    0,
)
_MP3_BITRATES_V2_L3 = (
    0,
    8,
    16,
    24,
    32,
    40,
    48,
    56,
    64,
    80,
    96,
    112,
    128,
    144,
    160,
    0,
)


@dataclass(frozen=True)
class TranscribeStageResult:
    """Summary of one audio transcription stage execution."""

    transcribed_count: int
    ready_count: int
    too_short_count: int
    failed_count: int


def is_audio_enabled(settings: Settings) -> bool:
    """Return True iff Groq API key and transcription model are both configured."""
    return bool(settings.groq_api_key and settings.model_transcribe_groq)


def default_audio_dir() -> Path:
    """Return default system temp root for transient audio staging."""
    return Path(tempfile.gettempdir()) / "verisynth_audio"


def _validate_safe_id(value: str, label: str) -> str:
    if not _SAFE_ID_RE.match(value):
        raise ValueError(f"Unsafe {label}: invalid path identifier.")
    return value


def _run_audio_dir(audio_dir: Path, run_id: str) -> Path:
    safe_run = _validate_safe_id(run_id, "run_id")
    base = audio_dir.resolve()
    target = (base / safe_run).resolve()
    if not target.is_relative_to(base):
        raise ValueError("Resolved audio directory escaped staging root.")
    return target


def stage_audio_file(
    audio_dir: Path,
    run_id: str,
    interview_id: str,
    ext: str,
    raw_bytes: bytes,
) -> Path:
    """Write validated audio bytes to an isolated UUID path (never uses user filename)."""
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise IngestError("FILE_TYPE", f"Unsupported audio extension '{ext}'.")
    safe_iv = _validate_safe_id(interview_id, "interview_id")
    run_dir = _run_audio_dir(audio_dir, run_id)
    run_dir.mkdir(parents=True, exist_ok=True)
    target = (run_dir / f"{safe_iv}{ext}").resolve()
    if not target.is_relative_to(run_dir):
        raise ValueError("Resolved audio path escaped run staging directory.")
    target.write_bytes(raw_bytes)
    return target


def find_staged_audio_file(audio_dir: Path, run_id: str, interview_id: str) -> Path | None:
    """Locate staged audio file for an interview without trusting user filenames."""
    safe_iv = _validate_safe_id(interview_id, "interview_id")
    run_dir = _run_audio_dir(audio_dir, run_id)
    for ext in sorted(ALLOWED_AUDIO_EXTENSIONS):
        candidate = (run_dir / f"{safe_iv}{ext}").resolve()
        if candidate.is_relative_to(run_dir) and candidate.is_file():
            return candidate
    return None


def delete_staged_audio_file(audio_dir: Path, run_id: str, interview_id: str) -> None:
    """Delete staged audio file for a single interview if present."""
    safe_iv = _validate_safe_id(interview_id, "interview_id")
    run_dir = _run_audio_dir(audio_dir, run_id)
    for ext in ALLOWED_AUDIO_EXTENSIONS:
        candidate = (run_dir / f"{safe_iv}{ext}").resolve()
        if candidate.is_relative_to(run_dir):
            candidate.unlink(missing_ok=True)
    if run_dir.is_dir() and not any(run_dir.iterdir()):
        run_dir.rmdir()


def delete_run_audio_dir(audio_dir: Path, run_id: str) -> None:
    """Remove all staged audio files for a run."""
    run_dir = _run_audio_dir(audio_dir, run_id)
    if run_dir.is_dir():
        shutil.rmtree(run_dir, ignore_errors=True)


def _wav_duration_seconds(raw_bytes: bytes) -> float:
    if len(raw_bytes) < 12 or raw_bytes[:4] != b"RIFF" or raw_bytes[8:12] != b"WAVE":
        raise IngestError("FILE_TYPE", "Invalid WAV audio header.")
    try:
        with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
    except (wave.Error, EOFError) as exc:
        raise IngestError("FILE_TYPE", "Corrupted or unsupported WAV file.") from exc
    if rate <= 0:
        raise IngestError("FILE_TYPE", "Invalid WAV sample rate.")
    return round(frames / float(rate), 3)


def _skip_id3v2(raw_bytes: bytes) -> int:
    if len(raw_bytes) >= 10 and raw_bytes[:3] == b"ID3":
        size_bytes = raw_bytes[6:10]
        if all(b < 0x80 for b in size_bytes):
            tag_size = (
                (size_bytes[0] << 21) | (size_bytes[1] << 14) | (size_bytes[2] << 7) | size_bytes[3]
            )
            return min(len(raw_bytes), 10 + tag_size)
    return 0


def _mp3_duration_seconds(raw_bytes: bytes) -> float | None:
    has_id3 = len(raw_bytes) >= 3 and raw_bytes[:3] == b"ID3"
    offset = _skip_id3v2(raw_bytes) if has_id3 else 0
    sync_pos = -1
    search_end = min(len(raw_bytes) - 1, offset + 4096)
    for idx in range(offset, max(offset, search_end)):
        if raw_bytes[idx] == 0xFF and (raw_bytes[idx + 1] & 0xE0) == 0xE0:
            sync_pos = idx
            break

    if not has_id3 and sync_pos != 0:
        raise IngestError("FILE_TYPE", "Invalid MP3 audio header.")
    if has_id3 and sync_pos < 0 and len(raw_bytes) <= offset:
        raise IngestError("FILE_TYPE", "MP3 file contains metadata without audio frames.")

    if sync_pos < 0 or sync_pos + 4 > len(raw_bytes):
        return None
    header = struct.unpack(">I", raw_bytes[sync_pos : sync_pos + 4])[0]
    version_bits = (header >> 19) & 0x03
    layer_bits = (header >> 17) & 0x03
    bitrate_idx = (header >> 12) & 0x0F
    if version_bits == 1 or layer_bits != 1:  # Layer III check for CBR duration estimate
        return None
    table = _MP3_BITRATES_V1_L3 if version_bits == 3 else _MP3_BITRATES_V2_L3
    kbps = table[bitrate_idx]
    if kbps <= 0:
        return None
    audio_bytes = max(0, len(raw_bytes) - sync_pos)
    return round((audio_bytes * 8.0) / (kbps * 1000.0), 3)


def _find_mp4_mvhd_duration(raw_bytes: bytes, start: int, end: int, depth: int = 0) -> float | None:
    if depth > 4:
        return None
    pos = start
    while pos + 8 <= end:
        box_size = struct.unpack(">I", raw_bytes[pos : pos + 4])[0]
        box_type = raw_bytes[pos + 4 : pos + 8]
        header_len = 8
        if box_size == 1:
            if pos + 16 > end:
                return None
            box_size = struct.unpack(">Q", raw_bytes[pos + 8 : pos + 16])[0]
            header_len = 16
        elif box_size == 0:
            box_size = end - pos
        if box_size < header_len or pos + box_size > end:
            return None

        payload_start = pos + header_len
        payload_end = pos + box_size
        if box_type == b"mvhd":
            if payload_start + 4 > payload_end:
                return None
            version = raw_bytes[payload_start]
            if version == 0 and payload_start + 20 <= payload_end:
                timescale, duration = struct.unpack(
                    ">II", raw_bytes[payload_start + 12 : payload_start + 20]
                )
                return round(duration / float(timescale), 3) if timescale > 0 else None
            if version == 1 and payload_start + 32 <= payload_end:
                timescale, duration = struct.unpack(
                    ">IQ", raw_bytes[payload_start + 20 : payload_start + 32]
                )
                return round(duration / float(timescale), 3) if timescale > 0 else None
            return None
        if box_type in (b"moov", b"trak", b"mdia"):
            found = _find_mp4_mvhd_duration(raw_bytes, payload_start, payload_end, depth + 1)
            if found is not None:
                return found
        pos += box_size
    return None


def _m4a_duration_seconds(raw_bytes: bytes) -> float | None:
    if len(raw_bytes) < 12 or raw_bytes[4:8] != b"ftyp":
        raise IngestError("FILE_TYPE", "Invalid M4A/MP4 audio header.")
    return _find_mp4_mvhd_duration(raw_bytes, 0, len(raw_bytes))


def validate_audio_bytes(raw_bytes: bytes, *, filename: str) -> tuple[str, float | None]:
    """Validate audio extension, 25 MB limit, magic bytes, and optional duration."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise IngestError(
            "FILE_TYPE",
            f"Unsupported audio extension '{ext or '(none)'}'. Allowed: .mp3, .wav, .m4a.",
        )
    if not raw_bytes:
        raise IngestError("VALIDATION_ERROR", "Uploaded audio file is empty.")
    if len(raw_bytes) > MAX_AUDIO_BYTES:
        raise IngestError(
            "FILE_TOO_LARGE",
            "Audio file exceeds the 25 MB free-tier upload limit.",
        )

    if ext == ".wav":
        return ext, _wav_duration_seconds(raw_bytes)
    if ext == ".mp3":
        return ext, _mp3_duration_seconds(raw_bytes)
    return ext, _m4a_duration_seconds(raw_bytes)


def check_audio_minutes_cap(
    existing_interviews: Sequence[dict[str, Any]],
    new_audio_seconds: float | None,
    max_audio_minutes_per_run: int,
) -> None:
    """Enforce MAX_AUDIO_MINUTES_PER_RUN across all audio interviews in the run."""
    total_seconds = sum(
        float(iv["audio_seconds"])
        for iv in existing_interviews
        if iv.get("source_type") == "audio" and iv.get("audio_seconds") is not None
    )
    if new_audio_seconds is not None:
        total_seconds += new_audio_seconds
    cap_seconds = max_audio_minutes_per_run * 60.0
    if total_seconds > cap_seconds:
        raise IngestError(
            "FILE_TOO_LARGE",
            f"Total audio duration exceeds {max_audio_minutes_per_run} minutes per run.",
        )


def run_transcribe_stage(
    conn: sqlite3.Connection,
    router: ProviderRouter,
    run_id: str,
    *,
    audio_dir: Path,
    names_to_scrub: Sequence[str] = (),
    min_ready_interviews: int = 5,
) -> TranscribeStageResult:
    """Transcribe pending audio interviews via Whisper, scrub PII, parse turns, and delete audio."""
    interviews = repositories.list_interviews(conn, run_id)
    pending_audio = [
        iv for iv in interviews if iv["source_type"] == "audio" and iv["status"] == "pending"
    ]
    if not pending_audio:
        ready_count = repositories.count_ready_interviews(conn, run_id)
        return TranscribeStageResult(0, ready_count, 0, 0)

    transcribed = 0
    too_short = 0
    failed = 0
    codec_failures = 0

    for iv in pending_audio:
        iid = str(iv["id"])
        pid = str(iv["participant_id"])
        audio_path = find_staged_audio_file(audio_dir, run_id, iid)
        if audio_path is None:
            failed += 1
            with transaction(conn):
                repositories.update_interview_transcription(
                    conn,
                    iid,
                    scrubbed_text="",
                    word_count=0,
                    status="failed",
                    turns=[],
                )
                repositories.add_run_event(
                    conn,
                    run_id=run_id,
                    stage="transcribe",
                    level="error",
                    message=f"Staged audio missing for {pid}; marked failed.",
                )
            continue

        try:
            raw_transcript = router.transcribe(audio_path)
        except ProviderInvalidResponseError:
            failed += 1
            codec_failures += 1
            delete_staged_audio_file(audio_dir, run_id, iid)
            with transaction(conn):
                repositories.update_interview_transcription(
                    conn,
                    iid,
                    scrubbed_text="",
                    word_count=0,
                    status="failed",
                    turns=[],
                )
                repositories.add_run_event(
                    conn,
                    run_id=run_id,
                    stage="transcribe",
                    level="error",
                    message=f"Unsupported or corrupt audio codec for {pid}; marked failed.",
                    provider="groq",
                )
            continue

        scrubbed = scrub_text(raw_transcript, names_to_scrub=names_to_scrub)
        turns = parse_turns(scrubbed.text, source_type="audio")
        word_count = len(scrubbed.text.split())
        iv_status = "ready" if word_count >= MIN_READY_WORDS else "too_short"
        if iv_status == "too_short":
            too_short += 1

        turn_rows = [
            {
                "id": str(uuid.uuid4()),
                "idx": turn.idx,
                "speaker": turn.speaker,
                "text": turn.text,
                "start_char": turn.start_char,
                "end_char": turn.end_char,
            }
            for turn in turns
        ]
        with transaction(conn):
            repositories.update_interview_transcription(
                conn,
                iid,
                scrubbed_text=scrubbed.text,
                word_count=word_count,
                status=iv_status,
                turns=turn_rows,
            )
            repositories.add_run_event(
                conn,
                run_id=run_id,
                stage="transcribe",
                level="info",
                message=f"Transcribed & scrubbed {pid} ({word_count} words, status={iv_status}).",
                provider="groq",
            )
        delete_staged_audio_file(audio_dir, run_id, iid)
        transcribed += 1

    ready_count = repositories.count_ready_interviews(conn, run_id)
    log_structured(
        get_logger("verisynth.pipeline"),
        level="info",
        event="transcribe_stage_complete",
        run_id=run_id,
        stage="transcribe",
        provider="groq",
        ok=ready_count >= min_ready_interviews,
        detail=f"transcribed={transcribed},ready={ready_count},failed={failed}",
    )

    if ready_count < min_ready_interviews:
        delete_run_audio_dir(audio_dir, run_id)
        if codec_failures > 0:
            raise IngestError(
                "FILE_TYPE",
                "Audio transcription failed for unsupported/corrupt audio; "
                f"need {min_ready_interviews} ready interviews (found {ready_count}).",
            )
        raise IngestError(
            "NOT_ENOUGH_INTERVIEWS",
            f"Need at least {min_ready_interviews} ready interviews after transcription "
            f"(found {ready_count}).",
        )

    delete_run_audio_dir(audio_dir, run_id)
    return TranscribeStageResult(
        transcribed_count=transcribed,
        ready_count=ready_count,
        too_short_count=too_short,
        failed_count=failed,
    )
