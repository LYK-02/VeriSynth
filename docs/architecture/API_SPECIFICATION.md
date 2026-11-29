# API SPECIFICATION (REST, JSON)

Related: `DATABASE_SCHEMA.md`, `ERROR_HANDLING.md`, `VALIDATION_RULES.md`, `SECURITY.md`.
Base path `/api`. Auth: header `X-Run-Token` for every `/runs/{id}/…` call (token returned once at creation). No other auth.
Error shape: `{ "error": { "code": "STRING", "message": "human text", "retryable": bool } }`.

| Method | Path | Purpose | Success | Notable errors |
|---|---|---|---|---|
| GET | /health | Liveness + provider availability flags (no secrets) | 200 | — |
| POST | /runs | Create run: `{hypotheses:[…1–3], consent:true, names_to_scrub?:[]}` → `{run_id, token}` | 201 | `VALIDATION_ERROR`, `CONSENT_REQUIRED` |
| POST | /runs/{id}/interviews | Multipart upload or JSON paste; `participant_label?` | 201 `{interview_id, participant_id}` | `FILE_TYPE`, `FILE_TOO_LARGE`, `LIMIT_INTERVIEWS` |
| DELETE | /runs/{id}/interviews/{iid} | Remove before start | 204 | `RUN_STARTED` |
| POST | /runs/{id}/start | Begin pipeline (needs ≥ 5 ready interviews, ≥ 1 hypothesis) | 202 | `NOT_ENOUGH_INTERVIEWS`, `ALREADY_STARTED` |
| GET | /runs/{id} | Status: state, stage, progress %, provider in use, counts, events (last 20) | 200 | `RUN_NOT_FOUND`, `RUN_EXPIRED` |
| POST | /runs/{id}/retry | Retry failed stage | 202 | `NOT_RETRYABLE` |
| GET | /runs/{id}/review | Themes with computed counts, claims+quotes+offsets, hypothesis audit, unverified tray | 200 | `NOT_READY` |
| POST | /runs/{id}/themes/{tid}/decision | `{action: approve\|reject, note?, expected_version}` | 200 theme | `VERSION_CONFLICT`, `THEME_NOT_ACTIVE` |
| POST | /runs/{id}/themes/merge | `{theme_ids:[2+], new_title, expected_versions}` | 200 theme | `VERSION_CONFLICT`, `MERGE_INVALID` |
| POST | /runs/{id}/themes/{tid}/split | `{groups:[{title, claim_ids:[…]}, …≥2], expected_version}` | 200 themes | `SPLIT_INVALID`, `VERSION_CONFLICT` |
| PATCH | /runs/{id}/themes/{tid} | Rename `{title, expected_version}` | 200 | `VALIDATION_ERROR` |
| POST | /runs/{id}/lock | Lock review (all active themes must be approved or rejected) | 200 | `UNDECIDED_THEMES` |
| GET | /runs/{id}/brief?format=md\|json | Final brief | 200 / file | `NOT_LOCKED` |
| GET | /runs/{id}/audit | Decision log (paginated) | 200 | — |
| GET | /runs/{id}/usage | Calls/tokens per provider/stage (for AI Disclosure) | 200 | — |
| POST | /demo/benchmark | Create run preloaded with 12 synthetic interviews + hypotheses | 201 `{run_id, token}` | `DEMO_DISABLED` |
| DELETE | /runs/{id} | Delete all data | 204 | — |

## Rate limits (app-level)
20 req/min per IP on writes, 120 req/min on reads; `POST /runs` and `/demo/benchmark`: 10/hour per IP. Exceed → 429 `RATE_LIMITED` with `Retry-After`.

## Idempotency
`decision`, `merge`, `split`, `lock` accept `Idempotency-Key`; repeated key returns the first response. `expected_version` provides optimistic locking (`UPDATE_WORKFLOW.md`).

## Review payload (shape)
```json
{
 "run": {"state":"awaiting_review","total_interviewees":12},
 "hypotheses":[{"id":"h1","text":"…","verdict":"contradicted","support":2,"contradict":6,"soft":3,"total":12}],
 "themes":[{"id":"t1","title":"Manual invoice entry","status":"proposed","version":1,
   "unique_participants":7,"share":0.58,"weak":false,
   "claims":[{"id":"c1","participant_id":"P03","type":"pain","quote":"…","start":120,"end":188}]}],
 "unverified":[{"id":"c9","participant_id":"P05","quote":"…","reason":"not_found"}]
}
```
