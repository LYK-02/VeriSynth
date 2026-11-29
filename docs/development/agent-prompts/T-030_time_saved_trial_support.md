# T-030 — Time-saved trial support
Humans run the stopwatch; the agent builds the recording sheet and the report.
```
Read AGENTS.md, docs/quality/TESTING_STRATEGY.md (Time-saved trial), docs/delivery/DEMO_GUIDE.md, docs/operations/OBSERVABILITY.md.
Task: create docs/delivery/evidence/time_trial_sheet.md (a fill-in table for manual vs VeriSynth runs: person, date, device, models used, start/stop times, pipeline-only minutes, human-review minutes, decisions made, errors, notes) and a script scripts/time_report.py that reads a filled JSON/CSV of trials and outputs the Time-Saved Report markdown (task before/after, mean/min/max minutes, minutes saved, percent saved, number of trials, caveats). Use ONLY measured values from the file; if fewer than 2 trials exist, the report must say so and avoid percentages as headline claims.
Do not invent numbers anywhere. Run the script on a clearly labeled DUMMY file to test it, then delete the dummy.
```
