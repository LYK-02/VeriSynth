"""Turn-preserving token-budget chunking for extraction prompts."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

# Conservative BPE approximation for English transcripts: ~1.35 tokens per whitespace word.
WORDS_TO_TOKENS_MULTIPLIER = 1.35
DEFAULT_MAX_CHUNK_TOKENS = 2500


class TurnLike(Protocol):
    """Minimal structural interface required to chunk parsed transcript turns."""

    idx: int
    speaker: str
    text: str
    start_char: int
    end_char: int


@dataclass(frozen=True)
class TextChunk:
    """One prompt chunk composed of contiguous turns (or sub-slices of an oversized turn)."""

    chunk_idx: int
    text: str
    estimated_tokens: int
    turn_indices: tuple[int, ...]


def estimate_tokens(text: str) -> int:
    """Estimate token count from whitespace word count using WORDS_TO_TOKENS_MULTIPLIER."""
    words = len(text.split())
    if words == 0:
        return 0
    return math.ceil(words * WORDS_TO_TOKENS_MULTIPLIER)


def _format_turn_line(speaker: str, text: str) -> str:
    return f"{speaker}: {text}"


def _split_oversized_turn(turn: TurnLike, max_tokens: int) -> list[str]:
    """Split a single turn exceeding max_tokens cleanly along word boundaries."""
    words = turn.text.split()
    max_words = max(1, int(max_tokens / WORDS_TO_TOKENS_MULTIPLIER) - 2)
    parts: list[str] = []
    for start in range(0, len(words), max_words):
        segment = " ".join(words[start : start + max_words])
        parts.append(_format_turn_line(turn.speaker, segment))
    return parts


def chunk_turns(
    turns: Sequence[TurnLike],
    max_tokens: int = DEFAULT_MAX_CHUNK_TOKENS,
) -> list[TextChunk]:
    """Group turns into <= max_tokens chunks without splitting turns unless one exceeds the cap."""
    if max_tokens <= 0:
        raise ValueError("max_tokens must be positive")

    chunks: list[TextChunk] = []
    buf_lines: list[str] = []
    buf_indices: list[int] = []
    buf_tokens = 0

    def _flush() -> None:
        nonlocal buf_lines, buf_indices, buf_tokens
        if not buf_lines:
            return
        chunk_text = "\n".join(buf_lines)
        chunks.append(
            TextChunk(
                chunk_idx=len(chunks),
                text=chunk_text,
                estimated_tokens=estimate_tokens(chunk_text),
                turn_indices=tuple(buf_indices),
            )
        )
        buf_lines = []
        buf_indices = []
        buf_tokens = 0

    for turn in turns:
        line = _format_turn_line(turn.speaker, turn.text)
        line_tokens = estimate_tokens(line)

        if line_tokens > max_tokens:
            _flush()
            for part in _split_oversized_turn(turn, max_tokens):
                chunks.append(
                    TextChunk(
                        chunk_idx=len(chunks),
                        text=part,
                        estimated_tokens=estimate_tokens(part),
                        turn_indices=(turn.idx,),
                    )
                )
            continue

        if buf_lines and (buf_tokens + line_tokens) > max_tokens:
            _flush()

        buf_lines.append(line)
        buf_indices.append(turn.idx)
        buf_tokens += line_tokens

    _flush()
    return chunks
