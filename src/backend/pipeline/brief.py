"""Stages 9-10: Decision brief generation, code re-verification, and template fallback."""

from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.backend.db import repositories
from src.backend.db.connection import transaction
from src.backend.llm.base import ProviderError
from src.backend.llm.router import ProviderRouter
from src.backend.llm.schemas import BriefNarrativeSection, BriefSingleSectionResponse
from src.backend.pipeline.ingest import MIN_READY_WORDS
from src.backend.pipeline.runner import PipelineStageError
from src.backend.pipeline.verify import MAX_QUOTE_WORDS, MIN_QUOTE_WORDS
from src.backend.util.normalize import normalize_quote

BRIEF_PROMPT_PATH = Path(__file__).resolve().parent.parent / "llm" / "prompts" / "brief.md"

_BLOCKQUOTE_LINE_RE = re.compile(r"^\s*>\s*(.+)$", re.MULTILINE)
_DOUBLE_QUOTE_RE = re.compile(r'["\u201c]([^"\u201d\n]*)["\u201d]')
_SINGLE_QUOTE_RE = re.compile(
    r"(?:^|[\s(\[\u2014:-])(['\u2018]((?:[^'\u2019\n]|(?<=\w)['\u2019](?=\w))+?)['\u2019])"
    r"(?=$|[\s.,;:!?)\]\u2014-])"
)
_PARTICIPANT_TOKEN_RE = re.compile(r"\bP(\d+)\b", re.IGNORECASE)
_HYPOTHESIS_TOKEN_RE = re.compile(r"\b(?:Hypothesis\s+|H)(\d+)\b", re.IGNORECASE)
_RATIO_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_])(\d[\d,]*(?:\.\d+)?)\s*(?:/|out of|of)\s*"
    r"(\d[\d,]*(?:\.\d+)?)(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
_PERCENT_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])(\d[\d,]*(?:\.\d+)?)\s*%")
_NUMBER_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])(\d[\d,]*(?:\.\d+)?)")


@dataclass(frozen=True)
class SectionAllowlist:
    """Strict DB-derived allowlist for re-verifying one LLM-written brief section."""

    normalized_quotes: frozenset[str]
    raw_quotes: tuple[str, ...]
    participant_ids: frozenset[str]
    hypothesis_indices: frozenset[int]
    allowed_counts: frozenset[int]
    allowed_percents: frozenset[int]
    allowed_ratios: frozenset[tuple[int, int]]
    passthrough_phrases: tuple[str, ...] = ()


def load_brief_prompt() -> str:
    """Read the versioned brief system prompt from llm/prompts/brief.md."""
    return BRIEF_PROMPT_PATH.read_text(encoding="utf-8")


def _mask_verified_quotes(text: str, allowlist: SectionAllowlist) -> tuple[bool, str]:
    """Validate every quoted string against verified DB quotes and mask valid spans."""
    working = text

    for match in _BLOCKQUOTE_LINE_RE.finditer(working):
        candidate = match.group(1).strip()
        if not candidate or normalize_quote(candidate) not in allowlist.normalized_quotes:
            return False, ""
    working = _BLOCKQUOTE_LINE_RE.sub(" __QUOTE__ ", working)

    # Consume exact wrapped raw quotes longest-first so quotes containing inner quotes stay intact.
    for raw_q in sorted(allowlist.raw_quotes, key=len, reverse=True):
        if not raw_q:
            continue
        for open_q, close_q in (('"', '"'), ("\u201c", "\u201d")):
            wrapped = f"{open_q}{raw_q}{close_q}"
            if wrapped in working:
                working = working.replace(wrapped, " __QUOTE__ ")

    def _check_double(match: re.Match[str]) -> str:
        inner = match.group(1)
        if not inner.strip() or normalize_quote(inner) not in allowlist.normalized_quotes:
            raise ValueError("unverified_quote")
        return " __QUOTE__ "

    try:
        working = _DOUBLE_QUOTE_RE.sub(_check_double, working)
    except ValueError:
        return False, ""

    if any(ch in working for ch in ('"', "\u201c", "\u201d")):
        return False, ""

    def _check_single(match: re.Match[str]) -> str:
        full_quoted = match.group(1)
        inner = match.group(2)
        if len(inner.strip()) >= 3 and normalize_quote(inner) not in allowlist.normalized_quotes:
            raise ValueError("unverified_quote")
        return match.group(0).replace(full_quoted, " __QUOTE__ ", 1)

    try:
        working = _SINGLE_QUOTE_RE.sub(_check_single, working)
    except ValueError:
        return False, ""

    return True, working


def _mask_passthrough_phrases(text: str, phrases: Sequence[str]) -> str:
    """Mask exact user-authored titles/hypotheses containing digits so they stay verbatim."""
    working = text
    candidates = sorted(
        {p.strip() for p in phrases if len(p.strip()) >= 6 and re.search(r"\d", p)},
        key=len,
        reverse=True,
    )
    for phrase in candidates:
        working = re.sub(re.escape(phrase), " __PHRASE__ ", working, flags=re.IGNORECASE)
    return working


def _verify_and_mask_ids(text: str, allowlist: SectionAllowlist) -> tuple[bool, str]:
    """Validate participant IDs (Pxx) and hypothesis references (Hx / Hypothesis x)."""
    valid_pids = {pid.upper() for pid in allowlist.participant_ids}

    def _check_pid(match: re.Match[str]) -> str:
        token = match.group(0).upper()
        if token not in valid_pids:
            raise ValueError("invalid_participant")
        return " __PID__ "

    def _check_hid(match: re.Match[str]) -> str:
        idx = int(match.group(1))
        if idx not in allowlist.hypothesis_indices:
            raise ValueError("invalid_hypothesis")
        return " __HID__ "

    try:
        masked = _PARTICIPANT_TOKEN_RE.sub(_check_pid, text)
        masked = _HYPOTHESIS_TOKEN_RE.sub(_check_hid, masked)
    except ValueError:
        return False, ""
    return True, masked


def _verify_numbers(text: str, allowlist: SectionAllowlist) -> bool:
    """Verify every ratio, percentage, and numeric count against DB allowlists."""

    def _check_ratio(match: re.Match[str]) -> str:
        raw_a, raw_b = match.group(1), match.group(2)
        if not (raw_a.isdigit() and raw_b.isdigit()):
            raise ValueError("non_integer_ratio")
        pair = (int(raw_a), int(raw_b))
        if pair not in allowlist.allowed_ratios:
            raise ValueError("ratio_mismatch")
        return " __RATIO__ "

    def _check_percent(match: re.Match[str]) -> str:
        raw_pct = match.group(1)
        if not raw_pct.isdigit() or int(raw_pct) not in allowlist.allowed_percents:
            raise ValueError("percent_mismatch")
        return " __PCT__ "

    try:
        masked = _RATIO_TOKEN_RE.sub(_check_ratio, text)
        masked = _PERCENT_TOKEN_RE.sub(_check_percent, masked)
    except ValueError:
        return False

    for match in _NUMBER_TOKEN_RE.finditer(masked):
        raw_num = match.group(1)
        if not raw_num.isdigit() or int(raw_num) not in allowlist.allowed_counts:
            return False
    return True


def verify_brief_section(text: str, allowlist: SectionAllowlist) -> tuple[bool, str | None]:
    """Deterministically re-verify all quotes, IDs, and numbers in one brief section."""
    cleaned = text.strip()
    if not cleaned:
        return False, "empty_section"

    quotes_ok, after_quotes = _mask_verified_quotes(cleaned, allowlist)
    if not quotes_ok:
        return False, "unverified_quote"

    after_phrases = _mask_passthrough_phrases(after_quotes, allowlist.passthrough_phrases)
    ids_ok, after_ids = _verify_and_mask_ids(after_phrases, allowlist)
    if not ids_ok:
        return False, "invalid_reference_id"

    if not _verify_numbers(after_ids, allowlist):
        return False, "number_mismatch"

    return True, None


def _pct_int(numerator: int, denominator: int) -> int:
    if denominator <= 0:
        return 0
    return round((numerator / denominator) * 100)


def _build_theme_allowlist(
    theme: Mapping[str, Any],
    hypotheses: Sequence[Mapping[str, Any]],
) -> SectionAllowlist:
    quotes = theme["quotes"]
    raw_quotes = tuple(str(q["quote"]) for q in quotes)
    norm_quotes = frozenset(normalize_quote(q) for q in raw_quotes if normalize_quote(q))
    pids = frozenset(str(q["participant_id"]) for q in quotes)
    h_indices = frozenset(int(h["idx"]) for h in hypotheses)
    u = int(theme["unique_participants"])
    total = int(theme["total_interviewees"])
    pct = int(theme["share_percent"])
    phrases = (str(theme["title"]), *(str(h["text"]) for h in hypotheses))
    return SectionAllowlist(
        normalized_quotes=norm_quotes,
        raw_quotes=raw_quotes,
        participant_ids=pids,
        hypothesis_indices=h_indices,
        allowed_counts=frozenset({u, total}),
        allowed_percents=frozenset({pct}),
        allowed_ratios=frozenset({(u, total)}),
        passthrough_phrases=phrases,
    )


def _build_executive_allowlist(
    *,
    ready_count: int,
    approved_themes: Sequence[Mapping[str, Any]],
    hypotheses: Sequence[Mapping[str, Any]],
) -> SectionAllowlist:
    raw_quotes = tuple(str(q["quote"]) for t in approved_themes for q in t["quotes"])
    norm_quotes = frozenset(normalize_quote(q) for q in raw_quotes if normalize_quote(q))
    pids = frozenset(str(q["participant_id"]) for t in approved_themes for q in t["quotes"])
    h_indices = frozenset(int(h["idx"]) for h in hypotheses)

    weak_count = sum(1 for t in approved_themes if bool(t["weak"]))
    counts: set[int] = {ready_count, len(approved_themes), len(hypotheses), weak_count}
    percents: set[int] = set()
    ratios: set[tuple[int, int]] = set()
    if approved_themes:
        ratios.add((weak_count, len(approved_themes)))

    for t in approved_themes:
        u = int(t["unique_participants"])
        tot = int(t["total_interviewees"])
        counts.update((u, tot))
        percents.add(int(t["share_percent"]))
        ratios.add((u, tot))

    for h in hypotheses:
        tot = int(h["total"])
        counts.add(tot)
        for key in ("support", "contradict", "soft", "mixed"):
            val = int(h[key])
            counts.add(val)
            ratios.add((val, tot))
            if tot > 0:
                percents.add(_pct_int(val, tot))

    phrases = tuple(
        [str(t["title"]) for t in approved_themes] + [str(h["text"]) for h in hypotheses]
    )
    return SectionAllowlist(
        normalized_quotes=norm_quotes,
        raw_quotes=raw_quotes,
        participant_ids=pids,
        hypothesis_indices=h_indices,
        allowed_counts=frozenset(counts),
        allowed_percents=frozenset(percents),
        allowed_ratios=frozenset(ratios),
        passthrough_phrases=phrases,
    )


def _build_contradictions_allowlist(
    *,
    ready_count: int,
    approved_themes: Sequence[Mapping[str, Any]],
    hypotheses: Sequence[Mapping[str, Any]],
) -> SectionAllowlist:
    weak_themes = [t for t in approved_themes if bool(t["weak"])]
    contradict_quotes = [
        q
        for t in approved_themes
        for q in t["quotes"]
        if bool(t["weak"])
        or q.get("stance") == "contradicts"
        or q.get("claim_type") == "polite_hypothetical"
    ]
    raw_quotes = tuple(str(q["quote"]) for q in contradict_quotes)
    norm_quotes = frozenset(normalize_quote(q) for q in raw_quotes if normalize_quote(q))
    pids = frozenset(str(q["participant_id"]) for t in approved_themes for q in t["quotes"])
    h_indices = frozenset(int(h["idx"]) for h in hypotheses)

    counts: set[int] = {ready_count, len(weak_themes), len(approved_themes)}
    percents: set[int] = set()
    ratios: set[tuple[int, int]] = set()
    if approved_themes:
        ratios.add((len(weak_themes), len(approved_themes)))

    for t in weak_themes:
        u = int(t["unique_participants"])
        tot = int(t["total_interviewees"])
        counts.update((u, tot))
        percents.add(int(t["share_percent"]))
        ratios.add((u, tot))

    for h in hypotheses:
        tot = int(h["total"])
        counts.add(tot)
        for key in ("support", "contradict", "soft", "mixed"):
            val = int(h[key])
            counts.add(val)
            ratios.add((val, tot))
            if tot > 0:
                percents.add(_pct_int(val, tot))

    phrases = tuple(
        [str(t["title"]) for t in approved_themes] + [str(h["text"]) for h in hypotheses]
    )
    return SectionAllowlist(
        normalized_quotes=norm_quotes,
        raw_quotes=raw_quotes,
        participant_ids=pids,
        hypothesis_indices=h_indices,
        allowed_counts=frozenset(counts),
        allowed_percents=frozenset(percents),
        allowed_ratios=frozenset(ratios),
        passthrough_phrases=phrases,
    )


def _template_executive_summary(
    *,
    ready_count: int,
    approved_themes: Sequence[Mapping[str, Any]],
    rejected_appendix: Sequence[Mapping[str, Any]],
    hypotheses: Sequence[Mapping[str, Any]],
) -> str:
    weak_count = sum(1 for t in approved_themes if bool(t["weak"]))
    verdict_parts = [f"H{h['idx']}: {h['verdict']}" for h in hypotheses]
    verdict_summary = "; ".join(verdict_parts) if verdict_parts else "none"
    base = (
        f"Synthesis of {ready_count} ready interviews: {len(approved_themes)} approved theme(s), "
        f"{len(rejected_appendix)} rejected theme(s), and {weak_count} weak signal(s). "
        f"Hypothesis verdicts — {verdict_summary}."
    )
    if not approved_themes:
        base += " No themes were approved during founder review."
    return base


def _template_theme_narrative(theme: Mapping[str, Any]) -> str:
    u = int(theme["unique_participants"])
    total = int(theme["total_interviewees"])
    pct = int(theme["share_percent"])
    weak_note = " Flagged as a weak signal." if theme["weak"] else ""
    return (
        f"{theme['title']} was voiced by {u} of {total} ready interviewees ({pct}%), "
        f"backed by {len(theme['quotes'])} verified quote(s).{weak_note}"
    )


def _template_contradictions_summary(
    *,
    weak_themes: Sequence[Mapping[str, Any]],
    contradicted_or_mixed: Sequence[Mapping[str, Any]],
) -> str:
    if not weak_themes and not contradicted_or_mixed:
        return (
            "No weak signals or contradicted/mixed hypotheses were observed in approved evidence."
        )
    parts: list[str] = []
    if weak_themes:
        weak_list = ", ".join(
            f"{t['title']} ({t['unique_participants']}/{t['total_interviewees']}, "
            f"{t['share_percent']}%)"
            for t in weak_themes
        )
        parts.append(f"Weak-signal approved themes: {weak_list}.")
    if contradicted_or_mixed:
        hyp_list = ", ".join(
            f"H{h['idx']} ({h['verdict']}: support={h['support']}, "
            f"contradict={h['contradict']}, soft={h['soft']}, mixed={h['mixed']} of {h['total']})"
            for h in contradicted_or_mixed
        )
        parts.append(f"Non-supported hypotheses: {hyp_list}.")
    return " ".join(parts)


def build_method_note(
    *,
    ready_count: int,
    too_short_participants: Sequence[str],
    unlabeled_participants: Sequence[str],
) -> dict[str, Any]:
    """Build deterministic 'How this was verified' method note with exact code thresholds."""
    thresholds = {
        "weak_signal_share_lt": repositories.WEAK_SIGNAL_THRESHOLD,
        "hypothesis_supported_min_support": repositories.HYPOTHESIS_SUPPORTED_MIN_SUPPORT,
        "hypothesis_supported_max_contradict": repositories.HYPOTHESIS_SUPPORTED_MAX_CONTRADICT,
        "hypothesis_contradicted_min_contradict": (
            repositories.HYPOTHESIS_CONTRADICTED_MIN_CONTRADICT
        ),
        "hypothesis_insufficient_max_decisive": (repositories.HYPOTHESIS_INSUFFICIENT_MAX_DECISIVE),
        "min_interview_words": MIN_READY_WORDS,
        "quote_min_words": MIN_QUOTE_WORDS,
        "quote_max_words": MAX_QUOTE_WORDS,
    }
    short_label = ", ".join(too_short_participants) if too_short_participants else "None"
    unlabeled_label = ", ".join(unlabeled_participants) if unlabeled_participants else "None"
    weak_pct = round(repositories.WEAK_SIGNAL_THRESHOLD * 100)
    sup_pct = round(repositories.HYPOTHESIS_SUPPORTED_MIN_SUPPORT * 100)
    sup_con_pct = round(repositories.HYPOTHESIS_SUPPORTED_MAX_CONTRADICT * 100)
    con_pct = round(repositories.HYPOTHESIS_CONTRADICTED_MIN_CONTRADICT * 100)
    insuf_pct = round(repositories.HYPOTHESIS_INSUFFICIENT_MAX_DECISIVE * 100)

    text = (
        "All uploaded interviews were scrubbed locally for PII before any model call and raw "
        "uploads were discarded. Quotes were verified deterministically in Python as exact "
        f"normalized substrings ({MIN_QUOTE_WORDS}-{MAX_QUOTE_WORDS} words) within a single "
        "interviewee turn (or unknown-speaker turns when unlabeled). Unverified claims were "
        "excluded from all counts and from this brief. "
        f"Unique-participant counts and shares were computed in SQL across {ready_count} ready "
        f"interviews (>= {MIN_READY_WORDS} words). "
        f"Weak-signal threshold: share < {weak_pct}% (< {repositories.WEAK_SIGNAL_THRESHOLD:.2f}). "
        f"Hypothesis verdicts: supported when support/N >= {sup_pct}% and contradict/N < "
        f"{sup_con_pct}%; contradicted when contradict/N >= {con_pct}% and contradict > support; "
        f"insufficient when (support + contradict)/N < {insuf_pct}%; mixed otherwise. "
        "Polite hypotheticals are tracked as soft signals and never count toward support. "
        "Every LLM-drafted narrative section was re-checked in code for verified quotes and exact "
        "DB numbers; mismatches triggered one regeneration or deterministic template replacement. "
        f"Excluded too-short interviews (< {MIN_READY_WORDS} words): {short_label}. "
        f"Unlabeled transcripts verified across full text: {unlabeled_label}."
    )
    return {
        "text": text,
        "thresholds": thresholds,
        "excluded_too_short_participants": list(too_short_participants),
        "unlabeled_speaker_participants": list(unlabeled_participants),
    }


def build_brief_llm_input(
    *,
    ready_count: int,
    hypotheses: Sequence[Mapping[str, Any]],
    approved_themes: Sequence[Mapping[str, Any]],
) -> str:
    """Build strict LLM prompt payload with ONLY approved themes, verified quotes, and verdicts."""
    payload = {
        "total_interviewees": ready_count,
        "hypotheses": [
            {
                "idx": int(h["idx"]),
                "text": str(h["text"]),
                "verdict": str(h["verdict"]),
                "support": int(h["support"]),
                "contradict": int(h["contradict"]),
                "soft": int(h["soft"]),
                "mixed": int(h["mixed"]),
                "total": int(h["total"]),
            }
            for h in hypotheses
        ],
        "approved_themes": [
            {
                "theme_id": str(t["id"]),
                "title": str(t["title"]),
                "description": str(t["description"]),
                "unique_participants": int(t["unique_participants"]),
                "total_interviewees": int(t["total_interviewees"]),
                "share_percent": int(t["share_percent"]),
                "weak": bool(t["weak"]),
                "quotes": [
                    {
                        "participant_id": str(q["participant_id"]),
                        "claim_type": str(q["claim_type"]),
                        "quote": str(q["quote"]),
                    }
                    for q in t["quotes"]
                ],
            }
            for t in approved_themes
        ],
    }
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    return f"<<<BEGIN_APPROVED_EVIDENCE>>>\n{serialized}\n<<<END_APPROVED_EVIDENCE>>>"


def _build_regen_user_prompt(
    *,
    section_name: str,
    failure_reason: str | None,
    section_context: Mapping[str, Any],
) -> str:
    serialized = json.dumps(dict(section_context), ensure_ascii=False, indent=2)
    return (
        f"Regenerate ONLY the '{section_name}' brief section.\n"
        f"The previous draft failed deterministic verification ({failure_reason or 'mismatch'}).\n"
        "Use ONLY verbatim quotes from the supplied quotes list (inside double quotes) and ONLY "
        "exact integer counts/percentages supplied below. Do not quote titles or verdicts.\n"
        'Return valid JSON only: {"text": "..."}\n\n'
        f"<<<BEGIN_APPROVED_EVIDENCE>>>\n{serialized}\n<<<END_APPROVED_EVIDENCE>>>"
    )


def _resolve_section_text(
    *,
    conn: sqlite3.Connection,
    router: ProviderRouter,
    run_id: str,
    section_label: str,
    event_tag: str,
    candidate_text: str,
    allowlist: SectionAllowlist,
    regen_context: Mapping[str, Any],
    template_text: str,
    system_prompt: str,
) -> tuple[str, str]:
    ok, reason = verify_brief_section(candidate_text, allowlist)
    if ok:
        return candidate_text.strip(), "llm"

    repositories.add_run_event(
        conn,
        run_id=run_id,
        stage="brief",
        level="warning",
        message=(f"Brief section '{event_tag}' failed verification ({reason}); regenerating once."),
    )

    regen_prompt = _build_regen_user_prompt(
        section_name=section_label,
        failure_reason=reason,
        section_context=regen_context,
    )
    try:
        regenerated, _meta = router.complete_json(
            "brief", system_prompt, regen_prompt, BriefSingleSectionResponse
        )
    except ProviderError:
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="brief",
            level="warning",
            message=(
                f"Provider unavailable while regenerating '{event_tag}'; "
                "using deterministic template."
            ),
        )
        return template_text, "template"

    ok_retry, reason_retry = verify_brief_section(regenerated.text, allowlist)
    if ok_retry:
        return regenerated.text.strip(), "llm_regenerated"

    repositories.add_run_event(
        conn,
        run_id=run_id,
        stage="brief",
        level="warning",
        message=(
            f"Brief section '{event_tag}' failed re-verification ({reason_retry}); "
            "replaced with deterministic template."
        ),
    )
    return template_text, "template"


def _match_theme_narrative(
    theme: Mapping[str, Any],
    raw_narratives: Mapping[str, str],
) -> str:
    tid = str(theme["id"])
    if tid in raw_narratives and raw_narratives[tid].strip():
        return raw_narratives[tid]
    title_lower = str(theme["title"]).strip().lower()
    for key, val in raw_narratives.items():
        if key.strip().lower() == title_lower and val.strip():
            return val
    return ""


def render_brief_markdown(payload: Mapping[str, Any]) -> str:
    """Render a locked, verified decision brief payload into clean Paper Trail Markdown."""
    facts = payload["run_facts"]
    too_short = facts.get("too_short_interviews", [])
    models = facts.get("models_used", [])
    lines: list[str] = [f"# {payload['title']}", ""]

    lines.append("## Run Facts")
    lines.append(f"- **Ready interviews:** {facts['ready_interviews']}")
    if too_short:
        short_desc = ", ".join(
            f"{iv['participant_id']} ({iv['word_count']} words)" for iv in too_short
        )
        lines.append(f"- **Excluded too-short interviews:** {short_desc}")
    else:
        lines.append("- **Excluded too-short interviews:** None")
    lines.append(f"- **Locked at:** {facts.get('locked_at') or 'Unknown'}")
    lines.append(f"- **Generated at:** {payload['generated_at']}")
    lines.append(f"- **Generation mode:** {payload['generated_by']}")
    if models:
        model_list = ", ".join(f"{m['provider']}/{m['model']} ({m['calls']} calls)" for m in models)
        lines.append(f"- **Models used:** {model_list}")
    else:
        lines.append("- **Models used:** None (deterministic template)")

    lines.extend(["", "## Executive Summary", str(payload["executive_summary"])])

    lines.extend(["", "## Hypothesis Verdicts"])
    for hyp in payload["hypotheses"]:
        lines.append(
            f"- **H{hyp['idx']} — {hyp['text']}**: `{hyp['verdict']}` "
            f"(support={hyp['support']}, contradict={hyp['contradict']}, "
            f"soft={hyp['soft']}, mixed={hyp['mixed']}, total={hyp['total']})"
        )

    lines.extend(["", "## Approved Themes"])
    if not payload["approved_themes"]:
        lines.append("- No themes were approved.")
    for theme in payload["approved_themes"]:
        weak_tag = " [Weak signal]" if theme["weak"] else ""
        lines.append(
            f"### {theme['title']} ({theme['unique_participants']}/"
            f"{theme['total_interviewees']}, {theme['share_percent']}%){weak_tag}"
        )
        if theme.get("narrative"):
            lines.append(str(theme["narrative"]))
            lines.append("")
        for q in theme["quotes"]:
            lines.append(f'- "{q["quote"]}" `[{q["participant_id"]}]` ({q["claim_type"]})')
        lines.append("")

    contradictions = payload["contradictions_and_weak_signals"]
    lines.extend(["## Contradictions & Weak Signals", str(contradictions["summary"])])
    for weak in contradictions.get("weak_themes", []):
        lines.append(
            f"- Weak theme: **{weak['title']}** ({weak['unique_participants']}/"
            f"{weak['total_interviewees']}, {weak['share_percent']}%)"
        )
    for hyp in contradictions.get("contradicted_or_mixed_hypotheses", []):
        lines.append(
            f"- **H{hyp['idx']}** (`{hyp['verdict']}`): support={hyp['support']}, "
            f"contradict={hyp['contradict']}, soft={hyp['soft']}, mixed={hyp['mixed']} "
            f"of {hyp['total']}"
        )

    lines.extend(["", "## Rejected by Founder (Appendix)"])
    if not payload["rejected_appendix"]:
        lines.append("- None")
    for rej in payload["rejected_appendix"]:
        reason = rej["reason"] or "No reason noted"
        lines.append(f"- **{rej['title']}** — {reason}")

    lines.extend(["", "## How This Was Verified", str(payload["method_note"]["text"]), ""])
    return "\n".join(lines)


def _assemble_evidence(
    conn: sqlite3.Connection,
    run: Mapping[str, Any],
    run_id: str,
) -> dict[str, Any]:
    interviews = repositories.list_interviews(conn, run_id)
    ready_interviews = [iv for iv in interviews if iv["status"] == "ready"]
    too_short_interviews = [
        {
            "participant_id": str(iv["participant_id"]),
            "word_count": int(iv["word_count"]),
            "original_name": str(iv["original_name"]),
        }
        for iv in interviews
        if iv["status"] == "too_short"
    ]
    ready_count = len(ready_interviews)
    unlabeled_pids = repositories.list_unlabeled_ready_participants(conn, run_id)

    hypotheses = [
        {
            "hypothesis_id": str(h["hypothesis_id"]),
            "idx": int(h["idx"]),
            "text": str(h["text"]),
            "verdict": str(h["verdict"]),
            "support": int(h["support"]),
            "contradict": int(h["contradict"]),
            "soft": int(h["soft"]),
            "mixed": int(h["mixed"]),
            "total": int(h["total"]),
        }
        for h in repositories.audit_hypotheses(conn, run_id)
    ]

    theme_counts = {
        str(t["theme_id"]): t for t in repositories.count_theme_participants(conn, run_id)
    }
    claims_by_theme = repositories.list_claims_for_active_themes(conn, run_id)
    all_themes = repositories.list_themes(conn, run_id)
    rejection_reasons = repositories.list_rejection_reasons(conn, run_id)

    approved_themes: list[dict[str, Any]] = []
    rejected_appendix: list[dict[str, Any]] = []
    for theme in all_themes:
        tid = str(theme["id"])
        status = str(theme["status"])
        if status == "approved":
            counts = theme_counts.get(tid, {})
            unique_cnt = int(counts.get("unique_participants", 0))
            total_cnt = int(counts.get("total_interviewees", ready_count))
            share = float(counts.get("share", 0.0))
            quotes = [
                {
                    "id": str(c["id"]),
                    "participant_id": str(c["participant_id"]),
                    "claim_type": str(c["claim_type"]),
                    "quote": str(c["quote"]),
                    "start": c.get("start_char"),
                    "end": c.get("end_char"),
                    "stance": c.get("stance"),
                    "verified": True,
                }
                for c in claims_by_theme.get(tid, [])
            ]
            approved_themes.append(
                {
                    "id": tid,
                    "title": str(theme["title"]),
                    "description": str(theme.get("description", "")),
                    "unique_participants": unique_cnt,
                    "total_interviewees": total_cnt,
                    "share": share,
                    "share_percent": _pct_int(unique_cnt, total_cnt),
                    "weak": bool(counts.get("weak", False)),
                    "quotes": quotes,
                }
            )
        elif status == "rejected":
            rejected_appendix.append(
                {
                    "id": tid,
                    "title": str(theme["title"]),
                    "reason": rejection_reasons.get(tid),
                }
            )

    return {
        "ready_count": ready_count,
        "total_uploaded": len(interviews),
        "too_short_interviews": too_short_interviews,
        "unlabeled_pids": unlabeled_pids,
        "locked_at": run.get("locked_at"),
        "hypotheses": hypotheses,
        "approved_themes": approved_themes,
        "rejected_appendix": rejected_appendix,
    }


def _aggregate_models_used(conn: sqlite3.Connection, run_id: str) -> list[dict[str, Any]]:
    rows = repositories.summarize_llm_usage(conn, run_id)
    by_model: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        key = (str(row["provider"]), str(row["model"]))
        entry = by_model.setdefault(
            key,
            {
                "provider": key[0],
                "model": key[1],
                "calls": 0,
                "ok_calls": 0,
                "prompt_tokens": 0,
                "completion_tokens": 0,
            },
        )
        entry["calls"] += int(row["calls"] or 0)
        entry["ok_calls"] += int(row["ok_calls"] or 0)
        entry["prompt_tokens"] += int(row["prompt_tokens"] or 0)
        entry["completion_tokens"] += int(row["completion_tokens"] or 0)
    return list(by_model.values())


def generate_and_save_brief(
    conn: sqlite3.Connection,
    router: ProviderRouter,
    run_id: str,
) -> dict[str, Any]:
    """Generate, re-verify, persist, and return the final brief for a locked run."""
    run = repositories.get_run(conn, run_id)
    if run is None:
        raise PipelineStageError("RUN_NOT_FOUND", f"Run '{run_id}' not found.", retryable=False)

    state = str(run["state"])
    if state not in ("locked", "generating_brief", "complete") or not run.get("locked_at"):
        raise PipelineStageError(
            "NOT_LOCKED",
            "Review must be locked before viewing or exporting the decision brief.",
            retryable=False,
        )

    existing = repositories.get_brief(conn, run_id)
    if existing is not None:
        return json.loads(str(existing["json"]))

    if state == "locked":
        with transaction(conn):
            repositories.update_run_state(conn, run_id, "generating_brief")

    evidence = _assemble_evidence(conn, run, run_id)
    ready_count: int = evidence["ready_count"]
    hypotheses: list[dict[str, Any]] = evidence["hypotheses"]
    approved_themes: list[dict[str, Any]] = evidence["approved_themes"]
    rejected_appendix: list[dict[str, Any]] = evidence["rejected_appendix"]

    weak_themes = [
        {
            "id": t["id"],
            "title": t["title"],
            "unique_participants": t["unique_participants"],
            "total_interviewees": t["total_interviewees"],
            "share": t["share"],
            "share_percent": t["share_percent"],
        }
        for t in approved_themes
        if t["weak"]
    ]
    contradicted_or_mixed = [
        h for h in hypotheses if h["verdict"] in ("contradicted", "mixed", "insufficient")
    ]

    tmpl_exec = _template_executive_summary(
        ready_count=ready_count,
        approved_themes=approved_themes,
        rejected_appendix=rejected_appendix,
        hypotheses=hypotheses,
    )
    tmpl_themes = {t["id"]: _template_theme_narrative(t) for t in approved_themes}
    tmpl_contradictions = _template_contradictions_summary(
        weak_themes=weak_themes,
        contradicted_or_mixed=contradicted_or_mixed,
    )

    system_prompt = load_brief_prompt()
    llm_input_prompt = build_brief_llm_input(
        ready_count=ready_count,
        hypotheses=hypotheses,
        approved_themes=approved_themes,
    )
    llm_input_obj = json.loads(
        llm_input_prompt.split("<<<BEGIN_APPROVED_EVIDENCE>>>\n", 1)[1].rsplit(
            "\n<<<END_APPROVED_EVIDENCE>>>", 1
        )[0]
    )

    draft: BriefNarrativeSection | None = None
    try:
        draft, _meta = router.complete_json(
            "brief", system_prompt, llm_input_prompt, BriefNarrativeSection
        )
    except ProviderError:
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="brief",
            level="warning",
            message=(
                "All LLM providers unavailable for brief; generated deterministic template brief."
            ),
        )

    regenerated_sections: list[str] = []
    templated_sections: list[str] = []
    theme_sources: dict[str, str] = {}

    if draft is None:
        exec_summary = tmpl_exec
        exec_source = "template"
        contradictions_text = tmpl_contradictions
        contradictions_source = "template"
        theme_narratives = dict(tmpl_themes)
        for t in approved_themes:
            theme_sources[t["id"]] = "template"
        generated_by = "template"
    else:
        exec_allowlist = _build_executive_allowlist(
            ready_count=ready_count,
            approved_themes=approved_themes,
            hypotheses=hypotheses,
        )
        exec_summary, exec_source = _resolve_section_text(
            conn=conn,
            router=router,
            run_id=run_id,
            section_label="executive_summary",
            event_tag="executive_summary",
            candidate_text=draft.executive_summary,
            allowlist=exec_allowlist,
            regen_context=llm_input_obj,
            template_text=tmpl_exec,
            system_prompt=system_prompt,
        )
        if exec_source == "llm_regenerated":
            regenerated_sections.append("executive_summary")
        elif exec_source == "template":
            templated_sections.append("executive_summary")

        theme_narratives = {}
        for t in approved_themes:
            tid = t["id"]
            candidate_t = _match_theme_narrative(t, draft.theme_narratives)
            t_allowlist = _build_theme_allowlist(t, hypotheses)
            t_ctx = {
                "total_interviewees": ready_count,
                "theme": next(
                    item for item in llm_input_obj["approved_themes"] if item["theme_id"] == tid
                ),
            }
            resolved_t, src_t = _resolve_section_text(
                conn=conn,
                router=router,
                run_id=run_id,
                section_label=f"theme:{t['title']}",
                event_tag=f"theme:{tid[:8]}",
                candidate_text=candidate_t,
                allowlist=t_allowlist,
                regen_context=t_ctx,
                template_text=tmpl_themes[tid],
                system_prompt=system_prompt,
            )
            theme_narratives[tid] = resolved_t
            theme_sources[tid] = src_t
            if src_t == "llm_regenerated":
                regenerated_sections.append(f"theme:{tid}")
            elif src_t == "template":
                templated_sections.append(f"theme:{tid}")

        if not draft.contradictions_summary.strip() and not (weak_themes or contradicted_or_mixed):
            contradictions_text = tmpl_contradictions
            contradictions_source = "none_needed"
        else:
            c_allowlist = _build_contradictions_allowlist(
                ready_count=ready_count,
                approved_themes=approved_themes,
                hypotheses=hypotheses,
            )
            c_ctx = {
                "total_interviewees": ready_count,
                "weak_themes": weak_themes,
                "hypotheses": llm_input_obj["hypotheses"],
            }
            contradictions_text, contradictions_source = _resolve_section_text(
                conn=conn,
                router=router,
                run_id=run_id,
                section_label="contradictions_summary",
                event_tag="contradictions_summary",
                candidate_text=draft.contradictions_summary,
                allowlist=c_allowlist,
                regen_context=c_ctx,
                template_text=tmpl_contradictions,
                system_prompt=system_prompt,
            )
        if contradictions_source == "llm_regenerated":
            regenerated_sections.append("contradictions_summary")
        elif contradictions_source == "template":
            templated_sections.append("contradictions_summary")

        applicable_sources = [exec_source, *theme_sources.values()]
        if contradictions_source != "none_needed":
            applicable_sources.append(contradictions_source)
        if all(src == "template" for src in applicable_sources):
            generated_by = "template"
        elif any(src == "template" for src in applicable_sources):
            generated_by = "llm_partial_template"
        else:
            generated_by = "llm_verified"

    generated_at = repositories.utc_now_iso()
    models_used = _aggregate_models_used(conn, run_id)
    method_note = build_method_note(
        ready_count=ready_count,
        too_short_participants=[iv["participant_id"] for iv in evidence["too_short_interviews"]],
        unlabeled_participants=evidence["unlabeled_pids"],
    )

    approved_out = [
        {
            "id": t["id"],
            "title": t["title"],
            "description": t["description"],
            "narrative": theme_narratives[t["id"]],
            "narrative_source": theme_sources[t["id"]],
            "unique_participants": t["unique_participants"],
            "total_interviewees": t["total_interviewees"],
            "share": t["share"],
            "share_percent": t["share_percent"],
            "weak": t["weak"],
            "quotes": [
                {
                    "id": q["id"],
                    "participant_id": q["participant_id"],
                    "claim_type": q["claim_type"],
                    "quote": q["quote"],
                    "start": q["start"],
                    "end": q["end"],
                    "verified": True,
                }
                for q in t["quotes"]
            ],
        }
        for t in approved_themes
    ]

    brief_payload: dict[str, Any] = {
        "run_id": run_id,
        "title": "VeriSynth Decision Brief",
        "generated_at": generated_at,
        "generated_by": generated_by,
        "run_facts": {
            "ready_interviews": ready_count,
            "too_short_interviews": evidence["too_short_interviews"],
            "total_uploaded": evidence["total_uploaded"],
            "locked_at": evidence["locked_at"],
            "models_used": models_used,
            "unlabeled_interviews_count": len(evidence["unlabeled_pids"]),
        },
        "executive_summary": exec_summary,
        "hypotheses": hypotheses,
        "approved_themes": approved_out,
        "contradictions_and_weak_signals": {
            "summary": contradictions_text,
            "summary_source": contradictions_source,
            "weak_themes": weak_themes,
            "contradicted_or_mixed_hypotheses": contradicted_or_mixed,
        },
        "rejected_appendix": rejected_appendix,
        "method_note": method_note,
        "verification_report": {
            "executive_summary_source": exec_source,
            "contradictions_source": contradictions_source,
            "theme_sources": theme_sources,
            "regenerated_sections": regenerated_sections,
            "templated_sections": templated_sections,
        },
    }
    markdown = render_brief_markdown(brief_payload)
    json_text = json.dumps(brief_payload, ensure_ascii=False)

    with transaction(conn):
        raced = repositories.get_brief(conn, run_id)
        if raced is not None:
            return json.loads(str(raced["json"]))
        repositories.save_brief(
            conn,
            run_id=run_id,
            markdown=markdown,
            json_text=json_text,
            generated_at=generated_at,
        )
        repositories.update_run_state(conn, run_id, "complete")
        repositories.add_run_event(
            conn,
            run_id=run_id,
            stage="brief",
            level="info",
            message=f"Decision brief generated ({generated_by}).",
        )

    return brief_payload
