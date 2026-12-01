"""Unit tests for scripts/time_report.py (T-030 time-saved report generator)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.time_report import load_trials, main, render_time_saved_report


def test_time_report_paired_csv_two_or_more_trials(tmp_path: Path) -> None:
    csv_path = tmp_path / "trials.csv"
    header = (
        "trial_id,person,date,mode,device,models_used,start_time,stop_time,"
        "total_minutes,pipeline_only_minutes,human_review_minutes,decisions_made,errors,notes"
    )
    rows = [
        header,
        "T1-manual,A,2026-12-14,manual,Laptop,n/a,10:00,11:20,80.0,,,,none,First run",
        "T2-manual,B,2026-12-14,manual,Laptop,n/a,10:00,11:00,60.0,,,,none,Second run",
        "T1-vs,A,2026-12-14,verisynth,Laptop,nemotron-3.5,14:00,14:10,10.0,1.0,9.0,6,none,Ok",
        "T2-vs,B,2026-12-14,verisynth,Laptop,gemini,14:00,14:18,,2.0,16.0,7,1 retry,Failover",
    ]
    csv_path.write_text("\n".join(rows), encoding="utf-8")

    trials = load_trials(csv_path)
    assert len(trials) == 4
    # T2-vs summed pipeline_only_minutes + human_review_minutes when total_minutes was blank
    assert trials[3].total_minutes == pytest.approx(18.0)

    report = render_time_saved_report(trials, source_label="trials.csv")
    # Manual mean = (80 + 60) / 2 = 70.00 min; VeriSynth mean = (10 + 18) / 2 = 14.00 min
    # Saved = 56.00 min (80.0%)
    assert "**Before (Manual) mean:** 70.00 min (range 60.00–80.00 min, n=2)" in report
    assert "**After (VeriSynth total) mean:** 14.00 min (range 10.00–18.00 min, n=2)" in report
    assert "**Measured time saved:** 56.00 min (80.0% reduction vs manual mean)" in report
    assert "| VeriSynth (pipeline only) | 2 | 1.50 min | 1.00 min | 2.00 min |" in report
    assert "| VeriSynth (human review) | 2 | 12.50 min | 9.00 min | 16.00 min |" in report
    assert "`T2-vs`: 1 retry" in report
    assert "`T1-manual`: none" not in report
    assert "Fewer than 2 trials" not in report


def test_time_report_under_two_trials_avoids_percentage_headline(tmp_path: Path) -> None:
    json_path = tmp_path / "single.json"
    json_path.write_text(
        json.dumps(
            {
                "trials": [
                    {
                        "trial_id": "T1-manual",
                        "person": "A",
                        "date": "2026-12-14",
                        "mode": "manual",
                        "device": "Linux",
                        "total_minutes": 65.0,
                    },
                    {
                        "trial_id": "T1-vs",
                        "person": "A",
                        "date": "2026-12-14",
                        "mode": "verisynth",
                        "device": "Linux",
                        "models_used": "nvidia/nemotron",
                        "total_minutes": 13.0,
                        "pipeline_only_minutes": 1.0,
                        "human_review_minutes": 12.0,
                        "decisions_made": 5,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    out_path = tmp_path / "out" / "report.md"
    exit_code = main([str(json_path), "--output", str(out_path)])
    assert exit_code == 0

    report = out_path.read_text(encoding="utf-8")
    assert "Fewer than 2 trials exist for at least one mode" in report
    assert "Percentage time savings are **not** reported as headline claims" in report
    assert "reduction vs manual mean" not in report
    assert "%" not in report
    assert "**Before (Manual) mean:** 65.00 min (n=1)" in report
    assert "**After (VeriSynth total) mean:** 13.00 min (n=1)" in report
    assert "**Measured difference:** 52.00 min" in report


def test_time_report_empty_and_validation_errors(tmp_path: Path) -> None:
    empty_json = tmp_path / "empty.json"
    empty_json.write_text("[]", encoding="utf-8")
    empty_report = render_time_saved_report(load_trials(empty_json))
    assert "**Manual trials measured:** 0" in empty_report
    assert "**VeriSynth trials measured:** 0" in empty_report
    assert "not measured" in empty_report

    bad_json = tmp_path / "bad.json"
    bad_json.write_text(
        json.dumps([{"mode": "manual", "total_minutes": -5}]),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="must be finite and >= 0"):
        load_trials(bad_json)

    bad_bool = tmp_path / "bool.json"
    bad_bool.write_text(
        json.dumps([{"mode": "manual", "total_minutes": True}]),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="got bool"):
        load_trials(bad_bool)

    bad_ext = tmp_path / "bad.txt"
    bad_ext.write_text("nope", encoding="utf-8")
    assert main([str(bad_ext)]) == 1
