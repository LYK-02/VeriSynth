# Time-Saved Report (`T-030`)

Related: [`docs/delivery/evidence/time_trial_sheet.md`](../evidence/time_trial_sheet.md), [`scripts/time_report.py`](../../../scripts/time_report.py), [`docs/quality/TESTING_STRATEGY.md`](../../quality/TESTING_STRATEGY.md), [`docs/planning/PRD.md`](../../planning/PRD.md).

---

## Status: **Not yet measured (awaiting 2-reviewer human stopwatch runs)**

Per VeriSynth's truthfulness rules (`AGENTS.md`, `DECISIONS.md`, `DEMO_GUIDE.md`), **zero projected, assumed, or synthetic time-saved percentages are reported here.** All target savings (such as `PRD.md`'s target `>= 70%` reduction) remain unverified hypotheses until paired human stopwatch trials are completed and logged.

---

## 1. Benchmark Trial Protocol
- **Dataset:** Identical 12 synthetic B2B discovery transcripts (`tests/fixtures/benchmark/P01.txt`–`P12.txt`, `11` ready + `1` `too_short`) and 3 hypotheses (`tests/fixtures/hypotheses.json`).
- **Sample design:** At least **2 reviewers** each run **both modes** (`>= 2` manual trials and `>= 2` VeriSynth trials to show variance):
  1. **Manual baseline (`manual`):** Start stopwatch before reading `P01`; read all 12 transcripts, extract pains/objections into a spreadsheet, count unique participants per theme, copy verbatim quotes, evaluate all 3 hypotheses, and draft a decision brief; stop timer when the brief is finished.
  2. **VeriSynth end-to-end (`verisynth`):** Start stopwatch when clicking **Try the 12-interview benchmark**; record **both** `pipeline_only_minutes` (to `awaiting_review`) and `human_review_minutes` (real Review Gate decisions + lock + brief `.md`/`.json` export); stop timer once final brief exports are downloaded.

---

## 2. Measured Results So Far

| Metric | Manual Baseline (12 interviews) | VeriSynth Full Run (Pipeline + Review Gate) | Measured Difference |
|---|---|---|---|
| Trials completed | `0` (`not yet measured`) | `0` (`not yet measured`) | `Pending >= 2 paired trials` |
| Mean / Min–Max minutes | `not yet measured` | `not yet measured` | `not yet measured` |
| Local pipeline-only timing note *(non-comparative)* | — | *`25.53 s` (`0.43 min`) measured locally on 2026-12-01 (`extract + cluster` to `awaiting_review` via NVIDIA NIM `nvidia/nemotron-3.5-lightning-30b-a3b`, excluding human review and `T-024` brief call)* | *Cannot compute time saved without human review + manual baseline* |

---

## 3. How This Report Will Be Populated After Trials (`T-030`)
1. Record real stopwatch runs in `docs/delivery/evidence/trials.csv` (matching the schema in [`time_trial_sheet.md`](../evidence/time_trial_sheet.md)).
2. Run the deterministic generator (verified by `tests/backend/test_time_report.py`, which also automatically suppresses `%` headline claims if either mode has `< 2` trials):
   ```bash
   python3 scripts/time_report.py docs/delivery/evidence/trials.csv --output docs/delivery/devpost/time_saved_report.md
   ```
3. Flip `T-030` to `☑` in [`TASK_TRACKER.md`](../../../TASK_TRACKER.md) and update the S1 landing page `Time saved` section with the measured mean, min, and max minutes.
