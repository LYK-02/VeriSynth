"""Interview ingestion, binary sniffing, duplicate detection, and speaker turn parsing."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from src.backend.pipeline.scrub import scrub_text
from src.backend.util.normalize import normalize_text

MIN_READY_WORDS = 150
MAX_TEXT_BYTES = 1_048_576
MAX_TEXT_WORDS = 20_000
ALLOWED_TEXT_EXTENSIONS = {".txt", ".vtt", ".md"}

_PARTICIPANT_LABEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.-]{0,19}$")
_VTT_TIMESTAMP_RE = re.compile(
    r"^\s*(?:\d{2}:)?\d{2}:\d{2}\.\d{3}\s*-->\s*(?:\d{2}:)?\d{2}:\d{2}\.\d{3}"
)
_VTT_VOICE_RE = re.compile(r"^\s*<v(?:\.[^>\s]+)?\s+([^>]+)>(.*?)(?:</v>)?\s*$", re.IGNORECASE)
_SPEAKER_PREFIX_RE = re.compile(r"^(?P<label>[A-Za-z][A-Za-z0-9 _.-]{0,30})\s*:\s*(?P<body>.*)$")
_INTERVIEWER_ROLES = {"interviewer", "moderator", "host", "researcher", "q"}
_INTERVIEWEE_ROLES = {
    "participant",
    "interviewee",
    "respondent",
    "customer",
    "user",
    "founder",
    "a",
}
_PID_ROLE_RE = re.compile(r"^p\d{2,}$", re.IGNORECASE)
_BINARY_MAGIC_PREFIXES = (
    b"%PDF-",
    b"\x89PNG\r\n\x1a\n",
    b"\xff\xd8\xff",
    b"PK\x03\x04",
    b"\x7fELF",
)


class IngestError(Exception):
    """Domain error using ERROR_HANDLING.md error codes."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ParsedTurn:
    """Single parsed transcript turn with exact offsets into scrubbed_text."""

    idx: int
    speaker: str
    text: str
    start_char: int
    end_char: int


@dataclass(frozen=True)
class IngestedInterview:
    """Result of validating, decoding, scrubbing, and parsing a single interview."""

    participant_id: str
    source_type: str
    original_name: str
    scrubbed_text: str
    word_count: int
    status: str
    content_hash: str
    turns: tuple[ParsedTurn, ...]
    warnings: tuple[str, ...]


def sanitize_filename(filename: str) -> str:
    """Return safe display basename stripped of path traversal and control characters."""
    base = Path(filename.replace("\\", "/")).name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip(" .")
    return (cleaned or "pasted_notes.txt")[:120]


def validate_participant_label(label: str) -> str:
    """Validate and normalize participant label per VALIDATION_RULES.md."""
    trimmed = label.strip()
    if not _PARTICIPANT_LABEL_RE.match(trimmed):
        raise IngestError(
            "VALIDATION_ERROR",
            "Participant label must be 1-20 alphanumeric/safe characters.",
        )
    return trimmed


def _is_binary_bytes(raw_bytes: bytes) -> bool:
    if b"\x00" in raw_bytes:
        return True
    if any(raw_bytes.startswith(sig) for sig in _BINARY_MAGIC_PREFIXES):
        return True
    sample = raw_bytes[:4096]
    if not sample:
        return False
    control_count = sum(1 for b in sample if b < 32 and b not in (9, 10, 12, 13))
    return (control_count / len(sample)) > 0.05


def decode_text_bytes(raw_bytes: bytes, *, filename: str | None = None) -> tuple[str, list[str]]:
    """Validate file extension/size/content and decode UTF-8 with latin-1 fallback warning."""
    if len(raw_bytes) > MAX_TEXT_BYTES:
        raise IngestError("FILE_TOO_LARGE", "Text upload exceeds 1 MB limit.")
    if filename is not None:
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_TEXT_EXTENSIONS:
            raise IngestError(
                "FILE_TYPE",
                f"Unsupported file extension '{ext or '(none)'}'. Allowed: .txt, .vtt, .md.",
            )
    if _is_binary_bytes(raw_bytes):
        raise IngestError("FILE_TYPE", "Binary content is not allowed for text interviews.")

    warnings: list[str] = []
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")
        warnings.append("Decoded file using latin-1 fallback (non-UTF-8 characters).")
    return text, warnings


def compute_content_hash(text: str) -> str:
    """Compute SHA-256 content hash over normalized text for duplicate detection."""
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def find_duplicate_participant(
    existing_scrubbed_texts: Sequence[tuple[str, str]],
    candidate_scrubbed_text: str,
) -> str | None:
    """Return matching participant_id if candidate matches an existing interview's content hash."""
    candidate_hash = compute_content_hash(candidate_scrubbed_text)
    for participant_id, existing_text in existing_scrubbed_texts:
        if compute_content_hash(existing_text) == candidate_hash:
            return participant_id
    return None


def _classify_role(label: str, *, has_interviewer: bool) -> str:
    low = label.strip().lower()
    if low in _INTERVIEWER_ROLES:
        return "interviewer"
    if low in _INTERVIEWEE_ROLES or _PID_ROLE_RE.match(low):
        return "interviewee"
    return "interviewee" if has_interviewer else "unknown"


def _strip_vtt_tags(text: str) -> str:
    return re.sub(r"</?(?:v|c|b|i|u|lang)(?:\.[^>]*)?>", "", text)


def parse_turns(scrubbed_text: str, source_type: str = "text") -> list[ParsedTurn]:
    """Parse speaker turns with exact [start_char, end_char) offsets into scrubbed_text."""
    is_vtt = source_type == "vtt" or scrubbed_text.lstrip().startswith("WEBVTT")
    lines = scrubbed_text.splitlines(keepends=True)

    # First pass: check whether an explicit interviewer label exists to disambiguate named roles.
    has_interviewer = False
    for line in lines:
        stripped = line.rstrip("\r\n")
        vm = _VTT_VOICE_RE.match(stripped) if is_vtt else None
        if vm and vm.group(1).strip().lower() in _INTERVIEWER_ROLES:
            has_interviewer = True
            break
        sm = _SPEAKER_PREFIX_RE.match(stripped)
        if sm and sm.group("label").strip().lower() in _INTERVIEWER_ROLES:
            has_interviewer = True
            break

    turns: list[ParsedTurn] = []
    active_speaker: str | None = None
    active_start: int | None = None
    active_end: int | None = None
    in_vtt_meta = False
    offset = 0

    def _flush_turn() -> None:
        nonlocal active_speaker, active_start, active_end
        if active_speaker is None or active_start is None or active_end is None:
            return
        chunk = scrubbed_text[active_start:active_end]
        # Trim trailing whitespace from turn boundaries while preserving internal offsets.
        trimmed_right = chunk.rstrip()
        if trimmed_right:
            trimmed_left = trimmed_right.lstrip()
            lead_delta = len(trimmed_right) - len(trimmed_left)
            s_idx = active_start + lead_delta
            e_idx = active_start + len(trimmed_right)
            turns.append(
                ParsedTurn(
                    idx=len(turns),
                    speaker=active_speaker,
                    text=scrubbed_text[s_idx:e_idx],
                    start_char=s_idx,
                    end_char=e_idx,
                )
            )
        active_speaker = None
        active_start = None
        active_end = None

    for idx_line, raw_line in enumerate(lines):
        line_len = len(raw_line)
        line_no_nl = raw_line.rstrip("\r\n")
        stripped = line_no_nl.strip()

        if is_vtt:
            if idx_line == 0 and stripped.startswith("WEBVTT"):
                offset += line_len
                continue
            if stripped.startswith(("NOTE", "STYLE", "REGION")):
                in_vtt_meta = True
                _flush_turn()
                offset += line_len
                continue
            if in_vtt_meta:
                if not stripped:
                    in_vtt_meta = False
                offset += line_len
                continue
            if _VTT_TIMESTAMP_RE.match(line_no_nl):
                _flush_turn()
                offset += line_len
                continue
            # Numeric VTT cue identifier immediately preceding a timestamp line.
            if stripped.isdigit() and idx_line + 1 < len(lines):
                if _VTT_TIMESTAMP_RE.match(lines[idx_line + 1].rstrip("\r\n")):
                    _flush_turn()
                    offset += line_len
                    continue

        if not stripped:
            _flush_turn()
            offset += line_len
            continue

        if is_vtt:
            vm = _VTT_VOICE_RE.match(line_no_nl)
            if vm:
                _flush_turn()
                speaker = _classify_role(vm.group(1), has_interviewer=has_interviewer)
                raw_body = vm.group(2)
                body = raw_body.strip()
                if body:
                    lead_ws = len(raw_body) - len(raw_body.lstrip())
                    body_start = offset + vm.start(2) + lead_ws
                    body_end = body_start + len(body)
                    active_speaker = speaker
                    active_start = body_start
                    active_end = body_end
                offset += line_len
                continue

        sm = _SPEAKER_PREFIX_RE.match(line_no_nl)
        if sm:
            label = sm.group("label").strip()
            low_label = label.lower()
            is_known_role = (
                low_label in _INTERVIEWER_ROLES
                or low_label in _INTERVIEWEE_ROLES
                or bool(_PID_ROLE_RE.match(low_label))
                or (has_interviewer and " " not in label)
            )
            if is_known_role:
                _flush_turn()
                speaker = _classify_role(label, has_interviewer=has_interviewer)
                body = _strip_vtt_tags(sm.group("body")) if is_vtt else sm.group("body")
                body_trimmed = body.strip()
                if body_trimmed:
                    body_start = offset + line_no_nl.find(body_trimmed, sm.start("body"))
                    body_end = body_start + len(body_trimmed)
                    active_speaker = speaker
                    active_start = body_start
                    active_end = body_end
                else:
                    active_speaker = speaker
                offset += line_len
                continue

        line_clean = _strip_vtt_tags(line_no_nl) if is_vtt else line_no_nl
        clean_trimmed = line_clean.strip()
        if not clean_trimmed:
            offset += line_len
            continue
        seg_start = offset + line_no_nl.find(clean_trimmed)
        seg_end = seg_start + len(clean_trimmed)
        if active_speaker is None:
            active_speaker = "unknown"
            active_start = seg_start
            active_end = seg_end
        elif active_start is None:
            active_start = seg_start
            active_end = seg_end
        else:
            active_end = seg_end

        offset += line_len

    _flush_turn()
    return turns


def ingest_interview(
    *,
    participant_id: str,
    source_type: str,
    raw_bytes: bytes | None = None,
    pasted_text: str | None = None,
    original_name: str = "pasted_notes.txt",
    names_to_scrub: Sequence[str] = (),
) -> IngestedInterview:
    """Validate, decode, locally PII-scrub, and parse speaker turns for one interview."""
    pid = validate_participant_label(participant_id)
    safe_name = sanitize_filename(original_name)
    warnings: list[str] = []

    if source_type == "paste":
        if pasted_text is None:
            raise IngestError("VALIDATION_ERROR", "Pasted interview text is required.")
        if len(pasted_text.encode("utf-8")) > MAX_TEXT_BYTES:
            raise IngestError("FILE_TOO_LARGE", "Pasted text exceeds 1 MB limit.")
        raw_text = pasted_text
    else:
        if raw_bytes is None:
            raise IngestError("VALIDATION_ERROR", "Uploaded file bytes are required.")
        raw_text, decode_warnings = decode_text_bytes(raw_bytes, filename=safe_name)
        warnings.extend(decode_warnings)

    word_count = len(raw_text.split())
    if word_count == 0:
        raise IngestError("VALIDATION_ERROR", "Interview text is empty.")
    if word_count > MAX_TEXT_WORDS:
        raise IngestError(
            "FILE_TOO_LARGE",
            f"Interview exceeds {MAX_TEXT_WORDS} word limit ({word_count} words).",
        )

    scrubbed = scrub_text(raw_text, names_to_scrub=names_to_scrub)
    turns = parse_turns(scrubbed.text, source_type=source_type)
    effective_words = (
        sum(len(t.text.split()) for t in turns)
        if source_type == "vtt" and turns
        else len(scrubbed.text.split())
    )
    status = "ready" if effective_words >= MIN_READY_WORDS else "too_short"

    return IngestedInterview(
        participant_id=pid,
        source_type=source_type,
        original_name=safe_name,
        scrubbed_text=scrubbed.text,
        word_count=effective_words,
        status=status,
        content_hash=compute_content_hash(scrubbed.text),
        turns=tuple(turns),
        warnings=tuple(warnings),
    )
