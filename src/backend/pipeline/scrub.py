"""Local pre-network PII scrubbing (never leaves server unscrubbed)."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

_URL_RE = re.compile(
    r"(?i)\b(?:https?://|www\.)[^\s<>()\[\]\"']+",
)
_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
)
# Phone formats: +country/area codes, (area) prefix, 3+3+4, or 3-4 local with 4-digit suffix.
_PHONE_RE = re.compile(
    r"(?<!\w)(?:"
    r"\+\d{1,3}(?:[\s.-]?\(?\d{1,4}\)?){2,4}"
    r"|\(\d{2,4}\)[\s.-]?\d{3,4}[\s.-]?\d{3,4}"
    r"|\d{3}[\s.-]\d{3}[\s.-]\d{4}"
    r"|\d{3}-\d{4}"
    r")(?!\w)"
)
# Long digit strings (6+ digits) such as account/order/SSN numbers; preserves VTT times and P01 IDs.
_ID_RE = re.compile(r"(?<!\w)(?:\d{3}-\d{2}-\d{4}|\d{6,})(?!\w)")

_PLACEHOLDER_TOKEN_RE = re.compile(r"\[(?:EMAIL|PHONE|URL|ID|NAME)\]")
_PARTICIPANT_ID_RE = re.compile(r"^P\d{2,}$", re.IGNORECASE)
_SPEAKER_LINE_PREFIX_RE = re.compile(
    r"^(?P<prefix>\s*(?:Interviewer|Interviewee|Participant|Moderator|Host|Researcher|"
    r"Respondent|Customer|User|Founder|Q|A|P\d{2,})\s*:)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ScrubResult:
    """Scrubbed transcript text and counts of replacements per category."""

    text: str
    counts: dict[str, int]


def _protect_spans(text: str) -> list[tuple[int, int]]:
    """Return sorted [start, end) spans that must never be scrubbed (prefixes & placeholders)."""
    spans: list[tuple[int, int]] = []
    offset = 0
    for line in text.splitlines(keepends=True):
        m = _SPEAKER_LINE_PREFIX_RE.match(line)
        if m:
            spans.append((offset, offset + m.end("prefix")))
        offset += len(line)
    for m in _PLACEHOLDER_TOKEN_RE.finditer(text):
        spans.append((m.start(), m.end()))
    for m in re.finditer(r"\bP\d{2}\b", text):
        spans.append((m.start(), m.end()))
    return spans


def _overlaps(start: int, end: int, protected: Sequence[tuple[int, int]]) -> bool:
    return any(not (end <= p_start or start >= p_end) for p_start, p_end in protected)


def _replace_outside_protected(
    text: str,
    pattern: re.Pattern[str],
    replacement: str,
) -> tuple[str, int]:
    """Replace regex matches that do not overlap protected spans."""
    protected = _protect_spans(text)
    pieces: list[str] = []
    last = 0
    count = 0
    for match in pattern.finditer(text):
        start, end = match.span()
        if _overlaps(start, end, protected):
            continue
        pieces.append(text[last:start])
        pieces.append(replacement)
        last = end
        count += 1
    if count == 0:
        return text, 0
    pieces.append(text[last:])
    return "".join(pieces), count


def scrub_text(text: str, names_to_scrub: Sequence[str] = ()) -> ScrubResult:
    """Scrub emails, URLs, phones, long digit IDs, and supplied names locally."""
    counts = {"email": 0, "url": 0, "phone": 0, "id": 0, "name": 0}
    current = text

    current, counts["url"] = _replace_outside_protected(current, _URL_RE, "[URL]")
    current, counts["email"] = _replace_outside_protected(current, _EMAIL_RE, "[EMAIL]")
    current, counts["phone"] = _replace_outside_protected(current, _PHONE_RE, "[PHONE]")
    current, counts["id"] = _replace_outside_protected(current, _ID_RE, "[ID]")

    cleaned_names = sorted(
        {
            n.strip()
            for n in names_to_scrub
            if n and len(n.strip()) >= 2 and not _PARTICIPANT_ID_RE.match(n.strip())
        },
        key=len,
        reverse=True,
    )
    if cleaned_names:
        name_pattern = re.compile(
            r"(?i)(?<!\w)(?:" + "|".join(re.escape(n) for n in cleaned_names) + r")(?!\w)"
        )
        current, counts["name"] = _replace_outside_protected(current, name_pattern, "[NAME]")

    return ScrubResult(text=current, counts=counts)
