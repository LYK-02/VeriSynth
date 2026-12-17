# BUG TRACKING

Related: `KNOWN_ISSUES.md`, `TESTING_STRATEGY.md`, `../../TASK_TRACKER.md`.

## Process
1. Log in the table below (or GitHub Issues with the same fields).
2. Severity: **S1** blocks benchmark flow/loses data/leaks secret · **S2** wrong output (counts/quotes) · **S3** UX defect · **S4** cosmetic.
3. S1/S2 fixed before any new feature; each gets a regression test.
4. On fix: add changelog line, close entry with commit id.

| ID | Date | Severity | Summary | Steps | Expected / actual | Owner | Status | Fix commit |
|---|---|---|---|---|---|---|---|---|
| B-001 | 2026-12-17 | S1 | Deployed `extract` `PROVIDER_UNAVAILABLE` + `Waiting for provider assignment` on Render | Deploy with missing `MODEL_*` or hit `429` burst across 4 extract workers | Startup/router should validate paired `MODEL_*`, recover short `429` waits, surface HTTP `4xx`, and keep `provider` past 20 events; instead returned `[]` / locked 60s and evicted provider warnings | A | Fixed | `9a88c0e` |
| B-002 | 2026-12-17 | S2 | Groq Whisper-only config (`MODEL_TRANSCRIBE_GROQ` without `MODEL_EXTRACT_FALLBACK_GROQ`) disabled audio | Set `NVIDIA_*` + `GROQ_API_KEY` + `MODEL_TRANSCRIBE_GROQ` only | `/api/health` should advertise `groq: true` and `router.transcribe()` should work while startup still requires a chat LLM; instead returned `groq: false` / `Transcription provider unavailable` | A | Fixed | `0294559` |
| B-003 | 2026-12-17 | S2 | S3 `Retry stage` polling could stall on `failed_retryable`, plus quoted `NEXT_PUBLIC_API_BASE` CSP fail | Click `Retry stage` before worker flips DB state, or set quoted env URL | SWR should keep polling cleanly after `202` retry and normalize quotes in `NEXT_PUBLIC_API_BASE`; instead `refreshInterval` stopped at `0` | B | Fixed | `0294559` |
| B-004 | 2026-12-17 | S3 | Hardcoded session brain path in two E2E specs | Run `npm --prefix src/frontend run test:e2e` without `PW_SCREENSHOT_DIR` | Screenshots should write to `src/frontend/test-results`; instead threw `ENOENT` | B | Fixed | `5e1d89f` |

## Triage rhythm
Daily 5 minutes at end-of-day sync. Freeze rule: from Dec 15, only S1/S2 fixes.
