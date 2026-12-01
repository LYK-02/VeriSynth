"""Generate a strictly measured Time-Saved Report Markdown from CSV or JSON trial logs."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

VALID_MODES = ("manual", "verisynth")


@dataclass(frozen=True)
class TrialRecord:
    """One measured stopwatch trial row (manual or VeriSynth)."""

    trial_id: str
    person: str
    date: str
    mode: str
    device: str
    models_used: str
    start_time: str
    stop_time: str
    total_minutes: float
    pipeline_only_minutes: float | None = None
    human_review_minutes: float | None = None
    decisions_made: int | None = None
    errors: str = ""
    notes: str = ""


@dataclass(frozen=True)
class DurationStats:
    """Summary statistics over a non-empty list of measured durations."""

    count: int
    mean: float
    minimum: float
    maximum: float


def _parse_optional_float(raw: Any, field: str, row_idx: int) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, bool):
        raise ValueError(f"Row {row_idx}: {field} must be a number, got bool.")
    if isinstance(raw, (int, float)):
        val = float(raw)
    elif isinstance(raw, str):
        text = raw.strip()
        if not text or text.lower() in {"null", "none", "n/a", "na", "-"}:
            return None
        try:
            val = float(text)
        except ValueError as exc:
            raise ValueError(f"Row {row_idx}: invalid number for {field}: {raw!r}") from exc
    else:
        raise ValueError(f"Row {row_idx}: invalid type for {field}.")
    if not math.isfinite(val) or val < 0:
        raise ValueError(f"Row {row_idx}: {field} must be finite and >= 0, got {val}.")
    return val


def _parse_optional_int(raw: Any, field: str, row_idx: int) -> int | None:
    if raw is None:
        return None
    if isinstance(raw, bool):
        raise ValueError(f"Row {row_idx}: {field} must be an integer, got bool.")
    if isinstance(raw, int):
        val = raw
    elif isinstance(raw, float):
        if not raw.is_integer():
            raise ValueError(f"Row {row_idx}: {field} must be an integer, got {raw}.")
        val = int(raw)
    elif isinstance(raw, str):
        text = raw.strip()
        if not text or text.lower() in {"null", "none", "n/a", "na", "-"}:
            return None
        try:
            val = int(text)
        except ValueError as exc:
            raise ValueError(f"Row {row_idx}: invalid integer for {field}: {raw!r}") from exc
    else:
        raise ValueError(f"Row {row_idx}: invalid type for {field}.")
    if val < 0:
        raise ValueError(f"Row {row_idx}: {field} must be >= 0, got {val}.")
    return val


def _str_field(row: dict[str, Any], key: str) -> str:
    val = row.get(key)
    return "" if val is None else str(val).strip()


def _parse_trial_row(raw: dict[str, Any], row_idx: int) -> TrialRecord:
    mode = _str_field(raw, "mode").lower()
    if mode not in VALID_MODES:
        raise ValueError(f"Row {row_idx}: mode must be 'manual' or 'verisynth', got {mode!r}.")

    pipeline_min = _parse_optional_float(
        raw.get("pipeline_only_minutes"), "pipeline_only_minutes", row_idx
    )
    review_min = _parse_optional_float(
        raw.get("human_review_minutes"), "human_review_minutes", row_idx
    )
    total_min = _parse_optional_float(raw.get("total_minutes"), "total_minutes", row_idx)

    if total_min is None:
        if mode == "verisynth" and pipeline_min is not None and review_min is not None:
            total_min = pipeline_min + review_min
        else:
            raise ValueError(f"Row {row_idx}: total_minutes is required.")
    if total_min <= 0:
        raise ValueError(f"Row {row_idx}: total_minutes must be > 0, got {total_min}.")

    trial_id = _str_field(raw, "trial_id") or f"row-{row_idx}"
    return TrialRecord(
        trial_id=trial_id,
        person=_str_field(raw, "person") or "unspecified",
        date=_str_field(raw, "date") or "unspecified",
        mode=mode,
        device=_str_field(raw, "device") or "unspecified",
        models_used=_str_field(raw, "models_used")
        or ("n/a" if mode == "manual" else "unspecified"),
        start_time=_str_field(raw, "start_time"),
        stop_time=_str_field(raw, "stop_time"),
        total_minutes=total_min,
        pipeline_only_minutes=pipeline_min,
        human_review_minutes=review_min,
        decisions_made=_parse_optional_int(raw.get("decisions_made"), "decisions_made", row_idx),
        errors=_str_field(raw, "errors"),
        notes=_str_field(raw, "notes"),
    )


def load_trials(input_path: Path) -> list[TrialRecord]:
    """Load trial records from a `.json` or `.csv` file without inventing missing metrics."""
    suffix = input_path.suffix.lower()
    raw_rows: list[dict[str, Any]]
    if suffix == ".json":
        payload = json.loads(input_path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and isinstance(payload.get("trials"), list):
            raw_rows = payload["trials"]
        elif isinstance(payload, list):
            raw_rows = payload
        else:
            raise ValueError("JSON input must be a list of trial objects or {'trials': [...]}.")
    elif suffix == ".csv":
        with input_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            raw_rows = [dict(row) for row in reader]
    else:
        raise ValueError(f"Unsupported input format {suffix!r}; expected .json or .csv.")

    records: list[TrialRecord] = []
    for idx, row in enumerate(raw_rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"Row {idx}: expected object, got {type(row).__name__}.")
        # Ignore completely blank CSV rows
        if not any(str(v).strip() for v in row.values() if v is not None):
            continue
        records.append(_parse_trial_row(row, idx))
    return records


def summarize_durations(values: Sequence[float]) -> DurationStats | None:
    """Compute count, mean, min, and max from measured values only."""
    if not values:
        return None
    return DurationStats(
        count=len(values),
        mean=statistics.fmean(values),
        minimum=min(values),
        maximum=max(values),
    )


def _fmt_min(value: float | None) -> str:
    return "not measured" if value is None else f"{value:.2f} min"


def _fmt_range(stats: DurationStats | None) -> str:
    if stats is None:
        return "not measured"
    return f"{stats.minimum:.2f}–{stats.maximum:.2f} min"


def _escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def _breakdown_row(label: str, stats: DurationStats | None, notes: str) -> str:
    count = stats.count if stats else 0
    mean_txt = _fmt_min(stats.mean if stats else None)
    min_txt = _fmt_min(stats.minimum if stats else None)
    max_txt = _fmt_min(stats.maximum if stats else None)
    return f"| {label} | {count} | {mean_txt} | {min_txt} | {max_txt} | {notes} |"


def render_time_saved_report(trials: Sequence[TrialRecord], source_label: str = "") -> str:
    """Render the Time-Saved Report Markdown using strictly measured trial records."""
    manual_trials = [t for t in trials if t.mode == "manual"]
    agent_trials = [t for t in trials if t.mode == "verisynth"]

    manual_stats = summarize_durations([t.total_minutes for t in manual_trials])
    agent_stats = summarize_durations([t.total_minutes for t in agent_trials])
    pipeline_stats = summarize_durations(
        [t.pipeline_only_minutes for t in agent_trials if t.pipeline_only_minutes is not None]
    )
    review_stats = summarize_durations(
        [t.human_review_minutes for t in agent_trials if t.human_review_minutes is not None]
    )

    sufficient_trials = len(manual_trials) >= 2 and len(agent_trials) >= 2
    minutes_saved: float | None = None
    percent_saved: float | None = None
    if manual_stats is not None and agent_stats is not None:
        minutes_saved = manual_stats.mean - agent_stats.mean
        if manual_stats.mean > 0:
            percent_saved = (minutes_saved / manual_stats.mean) * 100.0

    lines: list[str] = ["# Time-Saved Report", ""]
    if source_label:
        lines.extend([f"- **Measured input source:** `{source_label}`", ""])

    lines.extend(
        [
            "## Task Definition (Before vs After)",
            (
                "- **Task:** Synthesize 12 discovery interviews (`P01`–`P12`) against 3 product "
                "hypotheses into verified participant counts, verbatim quotes, hypothesis "
                "verdicts, and a locked decision brief."
            ),
            (
                "- **Before (Manual):** Read transcripts, tally themes and unique participants in "
                "a spreadsheet, copy quotes by hand, evaluate hypotheses, and draft a brief."
            ),
            (
                "- **After (VeriSynth):** Load/upload the 12 interviews, run automated scrub + "
                "extract + deterministic quote verification + SQL recount + clustering, complete "
                "human decisions in the Review Gate, lock, and export the brief."
            ),
            "",
            "## Sample Size & Measurement Notice",
            f"- **Manual trials measured:** {len(manual_trials)}",
            f"- **VeriSynth trials measured:** {len(agent_trials)}",
            f"- **Total trial runs recorded:** {len(trials)}",
        ]
    )

    if not sufficient_trials:
        lines.append(
            "- **Notice (fewer than 2 paired trials):** Fewer than 2 trials exist for at least "
            "one mode. Percentage time savings are **not** reported as headline claims until at "
            "least 2 manual and 2 VeriSynth trials are measured."
        )
    lines.append("")

    lines.append("## Headline Summary (Measured Only)")
    if sufficient_trials and manual_stats and agent_stats and minutes_saved is not None:
        pct_text = f"{percent_saved:.1f}%" if percent_saved is not None else "n/a"
        lines.extend(
            [
                (
                    f"- **Before (Manual) mean:** {manual_stats.mean:.2f} min "
                    f"(range {_fmt_range(manual_stats)}, n={manual_stats.count})"
                ),
                (
                    f"- **After (VeriSynth total) mean:** {agent_stats.mean:.2f} min "
                    f"(range {_fmt_range(agent_stats)}, n={agent_stats.count})"
                ),
                (
                    f"- **Measured time saved:** {minutes_saved:.2f} min "
                    f"({pct_text} reduction vs manual mean)"
                ),
            ]
        )
    else:
        manual_mean_txt = _fmt_min(manual_stats.mean if manual_stats else None)
        agent_mean_txt = _fmt_min(agent_stats.mean if agent_stats else None)
        lines.extend(
            [
                f"- **Before (Manual) mean:** {manual_mean_txt} (n={len(manual_trials)})",
                f"- **After (VeriSynth total) mean:** {agent_mean_txt} (n={len(agent_trials)})",
                (
                    f"- **Measured difference:** {_fmt_min(minutes_saved)} "
                    "(percentage omitted because fewer than 2 trials exist for both modes)"
                ),
            ]
        )
    lines.append("")

    lines.extend(
        [
            "## Duration Breakdown",
            "| Mode | Trials (n) | Mean | Min | Max | Notes |",
            "|---|---|---|---|---|---|",
            _breakdown_row(
                "Manual (total)",
                manual_stats,
                "Full manual reading, counting, quoting, brief",
            ),
            _breakdown_row(
                "VeriSynth (total)",
                agent_stats,
                "End-to-end incl. human Review Gate",
            ),
            _breakdown_row(
                "VeriSynth (pipeline only)",
                pipeline_stats,
                "Automated stages to Review Gate",
            ),
            _breakdown_row(
                "VeriSynth (human review)",
                review_stats,
                "Founder judgment in Review Gate + lock",
            ),
            "",
        ]
    )

    lines.extend(
        [
            "## Recorded Trials",
            (
                "| Trial | Person | Date | Mode | Device | Models | Total | Pipeline | "
                "Review | Decisions | Errors | Notes |"
            ),
            "|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
    )
    if not trials:
        lines.append("| — | — | — | — | — | — | — | — | — | — | — | No trial rows recorded |")
    else:
        for t in trials:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _escape_cell(t.trial_id),
                        _escape_cell(t.person),
                        _escape_cell(t.date),
                        t.mode,
                        _escape_cell(t.device),
                        _escape_cell(t.models_used),
                        f"{t.total_minutes:.2f} min",
                        _fmt_min(t.pipeline_only_minutes),
                        _fmt_min(t.human_review_minutes),
                        str(t.decisions_made) if t.decisions_made is not None else "n/a",
                        _escape_cell(t.errors) or "none",
                        _escape_cell(t.notes) or "—",
                    ]
                )
                + " |"
            )
    lines.append("")

    recorded_errors = [
        f"`{t.trial_id}`: {t.errors}"
        for t in trials
        if t.errors.strip().lower() not in {"", "none", "n/a", "na", "-"}
    ]
    lines.extend(
        [
            "## Caveats",
            (
                "- Trial data reflects the 12-interview synthetic benchmark "
                "(`tests/fixtures/benchmark/`), not unconsented external recordings."
            ),
            (
                "- Small-n stopwatch trials capture variance from reader speed, provider "
                "free-tier latency/failover, and Review Gate depth."
            ),
            (
                "- Human review time is deliberately preserved (not zeroed out) because the "
                "founder Review Gate is mandatory."
            ),
        ]
    )
    if not sufficient_trials:
        lines.append(
            "- **Incomplete sample:** fewer than 2 measured trials per mode; treat figures "
            "strictly as preliminary observations, not statistical claims."
        )
    if recorded_errors:
        lines.append("- **Errors observed during trials:** " + "; ".join(recorded_errors))
    else:
        lines.append("- **Errors observed during trials:** none recorded in trial input.")
    lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate a measured Time-Saved Report Markdown from CSV or JSON trials."
    )
    parser.add_argument("input_path", type=Path, help="Path to filled .csv or .json trials file")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional Markdown output file path (prints to stdout if omitted)",
    )
    args = parser.parse_args(argv)

    try:
        trials = load_trials(args.input_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    report = render_time_saved_report(trials, source_label=args.input_path.name)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
