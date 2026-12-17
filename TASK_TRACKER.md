# TASK TRACKER
Prompt for each task: `docs/development/agent-prompts/`.
Status: ☐ todo · ◐ in progress · ☑ done · ✖ cut. Owners: **A** = backend/pipeline, **B** = frontend/design/docs (swap if needed). Dates are targets (Paris-time deadline Dec 18 5 PM; internal submit Dec 17).

## Phase 0 — Setup (Nov 29–30)
- ☐ T-001 Verify free models + limits in Gemini/Groq/OpenRouter consoles; record in D-007 (A+B)
- ☑ T-002 Repo, .gitignore, CI-less lint/test scripts (A)
- ☐ T-003 Confirm teammate eligibility + Devpost team joined (A+B)

## Phase 1 — Core pipeline (Nov 30–Dec 5)
- ☑ T-010 SQLite schema + repositories (A)
- ☑ T-011 Ingest + speaker parsing + too_short rule (A)
- ☑ T-012 PII scrub + tests (A)
- ☑ T-013 Provider router + mocked-429 test (A)
- ☑ T-014 Extract stage + schema + prompts (A)
- ☑ T-015 Verify stage + tests incl. planted fake quote (A)
- ☑ T-016 Write 12-interview benchmark + expected_counts.json (B, with A review)
- ☑ T-017 Design tokens + base components (B)

## Phase 2 — Review gate (Dec 6–12)
- ☑ T-020 Cluster stage + recount + hypothesis rules (A)
- ☑ T-021 Review/decision/merge/split/lock APIs + versioning (A)
- ☑ T-022 S2 New Run + S3 Processing (B)
- ☑ T-023 S4 Review Gate UI (B, largest task)
- ☑ T-024 Brief generation + re-verification + templates fallback (A)
- ☑ T-025 S5 Brief + S6 Audit (B)
- ◐ T-026 Deploy skeleton to free hosts (A) — Vercel frontend live (`https://veri-synth-rolr.vercel.app/`); backend Docker/Render failover/diagnostics hardened locally; awaiting backend push/redeploy + live incognito smoke test (`A1`–`A16`) by human

## Phase 3 — Proof and polish (Dec 13–17)
- ◐ T-030 Stopwatch trial: manual vs agent, 12 interviews, 2 timers (A+B) — time_trial_sheet.md & scripts/time_report.py ready; awaiting human stopwatch runs
- ☑ T-031 Audio path (should-have) (A)
- ☑ T-032 Landing page S1 (B)
- ◐ T-033 Architecture diagram, AI Disclosure table from /usage, Human Judgment, Responsible AI sections (B) — Devpost drafts written under docs/delivery/devpost/; awaiting T-001/T-030 inputs, 3 live /usage runs, & PNG export
- ◐ T-034 Demo video ≤ 3 min uploaded to YouTube/Vimeo (A+B) — local `out/demo.mp4` (`2:31`, `10.34 MB`), `out/script.txt`, and `out/captions.srt` rendered & verified; awaiting upload to YouTube/Vimeo
- ☐ T-035 Devpost submission + test of public link in a fresh browser (A+B) — target Dec 17
