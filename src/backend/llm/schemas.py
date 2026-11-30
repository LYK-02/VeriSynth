"""Pydantic schemas and strict JSON parser for LLM stage outputs."""

from __future__ import annotations

import json
import re
from typing import Literal, TypeVar

from pydantic import BaseModel, Field

SchemaT = TypeVar("SchemaT", bound=BaseModel)

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL | re.IGNORECASE)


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


class ExtractClaimsResponse(BaseModel):
    """Extraction stage JSON response capped at 50 claims per chunk."""

    claims: list[ExtractedClaimItem] = Field(default_factory=list, max_length=50)


class ProposedThemeItem(BaseModel):
    """Single theme grouping proposed by the clustering stage."""

    title: str = Field(min_length=3, max_length=80)
    description: str = Field(default="", max_length=400)
    claim_ids: list[str] = Field(default_factory=list)


class ClusterThemesResponse(BaseModel):
    """Clustering stage JSON response."""

    themes: list[ProposedThemeItem] = Field(default_factory=list, max_length=20)


class BriefNarrativeSection(BaseModel):
    """Narrative section drafted for an approved brief."""

    executive_summary: str = Field(min_length=1, max_length=4000)
    theme_narratives: dict[str, str] = Field(default_factory=dict)
    contradictions_summary: str = Field(default="", max_length=2000)


def strip_json_fences(raw_text: str) -> str:
    """Remove optional surrounding markdown ```json fences without altering inner content."""
    text = raw_text.strip()
    match = _FENCE_RE.match(text)
    return match.group(1).strip() if match else text


def parse_and_validate_json(raw_text: str, schema: type[SchemaT]) -> SchemaT:
    """Parse JSON text and validate strictly against a Pydantic schema."""
    cleaned = strip_json_fences(raw_text)
    payload = json.loads(cleaned)
    return schema.model_validate(payload)
