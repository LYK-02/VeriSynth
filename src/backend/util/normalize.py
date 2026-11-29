"""Unicode/punctuation normalization with exact character position mapping back to source text."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

_QUOTE_MAP = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u2032": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u201f": '"',
    "\u2033": '"',
}

_DASH_MAP = {
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
    "\ufe58": "-",
    "\ufe63": "-",
    "\uff0d": "-",
}


@dataclass(frozen=True)
class NormalizedText:
    """Normalized string alongside per-character (start, end) spans into the original text."""

    text: str
    spans: tuple[tuple[int, int], ...]

    def map_span(self, norm_start: int, norm_end: int) -> tuple[int, int]:
        """Map a [norm_start, norm_end) slice back to original [start, end) character offsets."""
        if norm_start < 0 or norm_end <= norm_start or norm_end > len(self.spans):
            raise ValueError(f"Invalid normalized span [{norm_start}, {norm_end})")
        return self.spans[norm_start][0], self.spans[norm_end - 1][1]


def _normalize_char(ch: str) -> str:
    """Apply NFKC, quote/dash folding, and lowercasing to a single source character."""
    folded = unicodedata.normalize("NFKC", ch)
    out: list[str] = []
    for sub in folded:
        mapped = _QUOTE_MAP.get(sub, _DASH_MAP.get(sub, sub))
        out.append(mapped.lower())
    return "".join(out)


def normalize_with_map(text: str) -> NormalizedText:
    """Normalize text while tracking original character offsets for every normalized char."""
    chars: list[str] = []
    spans: list[tuple[int, int]] = []
    pending_space_start: int | None = None
    pending_space_end: int | None = None

    for idx, raw_ch in enumerate(text):
        for norm_ch in _normalize_char(raw_ch):
            if norm_ch.isspace():
                if chars:
                    if pending_space_start is None:
                        pending_space_start = idx
                    pending_space_end = idx + 1
                continue

            if pending_space_start is not None and pending_space_end is not None:
                chars.append(" ")
                spans.append((pending_space_start, pending_space_end))
                pending_space_start = None
                pending_space_end = None

            chars.append(norm_ch)
            spans.append((idx, idx + 1))

    return NormalizedText(text="".join(chars), spans=tuple(spans))


def normalize_text(text: str) -> str:
    """Normalize transcript or snippet text without returning the offset map."""
    return normalize_with_map(text).text


def normalize_quote(quote: str) -> str:
    """Normalize a candidate quote and strip outer quotation marks per VALIDATION_RULES.md."""
    cleaned = normalize_with_map(quote).text
    while cleaned:
        if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
            cleaned = normalize_with_map(cleaned[1:-1]).text
            continue
        if cleaned.startswith('"') or cleaned.endswith('"'):
            cleaned = normalize_with_map(cleaned.strip('"')).text
            continue
        break
    return cleaned
