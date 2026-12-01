# Time-Saved Stopwatch Trial Sheet (T-030)

Related: [`docs/quality/TESTING_STRATEGY.md`](../../quality/TESTING_STRATEGY.md) · [`docs/delivery/DEMO_GUIDE.md`](../DEMO_GUIDE.md) · [`scripts/time_report.py`](../../../scripts/time_report.py)

## Protocol
1. Use the same 12 synthetic interviews (`tests/fixtures/benchmark/P01.txt`–`P12.txt`) and hypotheses (`tests/fixtures/hypotheses.json`).
2. Run **2 participants** across **2 modes** (at least 2 manual trials and 2 VeriSynth trials to show variance):
   - **Manual:** Read all 12 transcripts, log pains/objections in a spreadsheet, count unique participants per theme, copy verbatim quotes, evaluate the 3 hypotheses, and write a brief. Start stopwatch before reading `P01`; stop when brief is complete.
   - **VeriSynth:** Start stopwatch at clicking **Try the 12-interview benchmark** (or upload start) → wait for pipeline → complete real decisions in Review Gate → lock → download `.md`/`.json` brief. Record both `pipeline_only_minutes` and `human_review_minutes`.
3. Record **only measured stopwatch numbers**. Never write projections or estimates here, and never record API keys or personal data.
4. Store filled trial logs (`trials.csv` or `trials.json`, never dummy data) and generate the report via:
   ```bash
   python3 scripts/time_report.py docs/delivery/evidence/trials.csv --output docs/delivery/devpost/time_saved_report.md
   ```

## Fill-in Trial Log

| trial_id | person | date | mode (`manual` \| `verisynth`) | device | models_used | start_time | stop_time | total_minutes | pipeline_only_minutes | human_review_minutes | decisions_made | errors | notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1-manual | | | manual | | n/a | | | | | | | | |
| T1-verisynth | | | verisynth | | | | | | | | | | |
| T2-manual | | | manual | | n/a | | | | | | | | |
| T2-verisynth | | | verisynth | | | | | | | | | | |

## CSV / JSON Input Format for `scripts/time_report.py`

CSV header (matching the table columns above):
```csv
trial_id,person,date,mode,device,models_used,start_time,stop_time,total_minutes,pipeline_only_minutes,human_review_minutes,decisions_made,errors,notes
```

JSON array (or `{"trials": [...]}`):
```json
[
  {
    "trial_id": "T1-manual",
    "person": "Reviewer A",
    "date": "2026-12-14",
    "mode": "manual",
    "device": "Laptop",
    "models_used": "n/a",
    "start_time": "10:00",
    "stop_time": "11:15",
    "total_minutes": 75.0,
    "pipeline_only_minutes": null,
    "human_review_minutes": null,
    "decisions_made": 0,
    "errors": "",
    "notes": ""
  }
]
```
