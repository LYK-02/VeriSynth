"""Pydantic schemas and strict JSON parser for LLM stage outputs."""

from __future__ import annotations

import json
import re
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, Field, field_validator

SchemaT = TypeVar("SchemaT", bound=BaseModel)

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL | re.IGNORECASE)
_INLINE_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL | re.IGNORECASE)
_THINK_PREFIX_RE = re.compile(r"^\s*<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)
_NULL_LITERALS = frozenset({"", "null", "none", "n/a"})


class ExtractedClaimItem(BaseModel):
    """Single verbatim claim proposed by the extraction stage."""

    participant_id: str = Field(min_length=1, max_length=20)
    claim_type: Literal[
        "pain",
        "objection",
        "workaround",
        "paid_signal",
        "polite_hypothetical",
        "other",
    ]
    summary: str = Field(min_length=1, max_length=300)
    quote: str = Field(min_length=1, max_length=1200)
    hypothesis_ref: str | None = Field(default=None, max_length=64)
    stance: Literal["supports", "contradicts", "neutral"] | None = None

    @field_validator("claim_type", mode="before")
    @classmethod
    def _normalize_claim_type(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("hypothesis_ref", mode="before")
    @classmethod
    def _normalize_hypothesis_ref(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip()
            return None if cleaned.lower() in _NULL_LITERALS else cleaned
        return value

    @field_validator("stance", mode="before")
    @classmethod
    def _normalize_stance(cls, value: Any) -> Any:
        if isinstance(value, str):
            cleaned = value.strip().lower()
            return None if cleaned in _NULL_LITERALS else cleaned
        return value


class ExtractClaimsResponse(BaseModel):
    """Extraction stage JSON response capped at 50 claims per chunk."""

    claims: list[ExtractedClaimItem] = Field(default_factory=list, max_length=50)


class ProposedThemeItem(BaseModel):
    """Single theme grouping proposed by the clustering stage."""

    title: str = Field(min_length=3, max_length=80)
    description: str = Field(default="", max_length=400)
    claim_ids: list[str] = Field(default_factory=list)

    @field_validator("title", mode="before")
    @classmethod
    def _normalize_title(cls, value: Any) -> Any:
        if isinstance(value, str):
            return " ".join(value.split()).strip()[:80]
        return value

    @field_validator("description", mode="before")
    @classmethod
    def _normalize_description(cls, value: Any) -> Any:
        if value is None:
            return ""
        if isinstance(value, str):
            return " ".join(value.split()).strip()[:400]
        return value


class ClusterThemesResponse(BaseModel):
    """Clustering stage JSON response."""

    themes: list[ProposedThemeItem] = Field(default_factory=list, max_length=20)


class BriefNarrativeSection(BaseModel):
    """Narrative section drafted for an approved brief."""

    executive_summary: str = Field(min_length=1, max_length=4000)
    theme_narratives: dict[str, str] = Field(default_factory=dict)
    contradictions_summary: str = Field(default="", max_length=2000)

    @field_validator("contradictions_summary", mode="before")
    @classmethod
    def _normalize_contradictions_summary(cls, value: Any) -> Any:
        if value is None:
            return ""
        return value

    @field_validator("theme_narratives", mode="before")
    @classmethod
    def _normalize_theme_narratives(cls, value: Any) -> Any:
        if value is None:
            return {}
        if isinstance(value, dict):
            return {str(k): ("" if v is None else str(v)) for k, v in value.items()}
        return value


class BriefSingleSectionResponse(BaseModel):
    """Single-section regeneration response after a brief verification mismatch."""

    text: str = Field(min_length=1, max_length=4000)


def strip_json_fences(raw_text: str) -> str:
    """Remove optional <think> tags, markdown ```json fences, or leading prose around JSON."""
    text = _THINK_PREFIX_RE.sub("", raw_text).strip()
    if text.startswith("{"):
        return text
    match = _FENCE_RE.match(text)
    if match:
        return match.group(1).strip()
    inline = _INLINE_FENCE_RE.search(text)
    if inline:
        return inline.group(1).strip()
    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if 0 <= first_brace < last_brace:
        return text[first_brace : last_brace + 1].strip()
    return text


def parse_and_validate_json(raw_text: str, schema: type[SchemaT]) -> SchemaT:
    """Parse JSON text and validate strictly against a Pydantic schema."""
    cleaned = strip_json_fences(raw_text)
    payload = json.loads(cleaned)
    return schema.model_validate(payload)
