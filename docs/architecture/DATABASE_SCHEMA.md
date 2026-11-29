# DATABASE SCHEMA (SQLite)

Related: `API_SPECIFICATION.md`, `UPDATE_WORKFLOW.md`, `MEMORY_SYSTEM.md`, `VALIDATION_RULES.md`.
All ids are TEXT UUIDv4 unless noted. All timestamps are UTC ISO-8601 TEXT. Foreign keys ON; `PRAGMA journal_mode=WAL`.

## runs
| col | type | notes |
|---|---|---|
| id | TEXT PK | |
| token_hash | TEXT | SHA-256 of run token; token itself never stored |
| state | TEXT | state machine value (`SYSTEM_ARCHITECTURE.md`) |
| failed_stage | TEXT NULL | |
| error_code | TEXT NULL | see `ERROR_HANDLING.md` |
| is_demo | INTEGER | 1 for benchmark |
| consent_at | TEXT NULL | when consent ticked |
| created_at, updated_at, expires_at | TEXT | expires_at = created + TTL |
| locked_at | TEXT NULL | set by Lock action |
| version | INTEGER | optimistic concurrency counter |

## hypotheses
`id, run_id FK, idx INTEGER (1..3), text TEXT (≤ 240 chars)`; UNIQUE(run_id, idx).

## interviews
`id, run_id FK, participant_id TEXT (P01…), source_type TEXT (text|vtt|md|paste|audio), original_name TEXT, scrubbed_text TEXT, word_count INTEGER, audio_seconds REAL NULL, status TEXT (pending|ready|too_short|failed)`; UNIQUE(run_id, participant_id).
Raw uploaded text/audio is **not** persisted after scrubbing/transcription (`MEMORY_PRIVACY.md`).

## turns
`id, interview_id FK, idx INTEGER, speaker TEXT (interviewee|interviewer|unknown), text TEXT, start_char INTEGER, end_char INTEGER` — offsets into `interviews.scrubbed_text`. Claims are only verified against `speaker='interviewee'` (or `unknown` if the file has no speaker labels).

## claims
| col | type | notes |
|---|---|---|
| id | TEXT PK | |
| run_id, interview_id | FK | |
| participant_id | TEXT | denormalized for fast `COUNT(DISTINCT)` |
| claim_type | TEXT | pain \| objection \| workaround \| paid_signal \| polite_hypothetical \| other |
| summary | TEXT | LLM short paraphrase (display only, never counted) |
| quote | TEXT | verbatim, as extracted |
| start_char, end_char | INTEGER NULL | set only if verified |
| verified | INTEGER | 1 only when code-verified |
| verify_reason | TEXT NULL | `ok` \| `not_found` \| `wrong_speaker` \| `too_short` \| `too_long` |
| hypothesis_id | TEXT NULL FK | which hypothesis it relates to |
| stance | TEXT NULL | supports \| contradicts \| neutral (LLM suggestion; used only by rules in `VALIDATION_RULES.md`) |
Index: (run_id, verified), (run_id, participant_id).

## themes
`id, run_id FK, title TEXT, description TEXT, status TEXT (proposed|approved|merged|split|rejected), merged_into TEXT NULL FK themes(id), origin TEXT (ai|human_split|human_merge), position INTEGER, created_at, updated_at, version INTEGER`.

## theme_claims
`theme_id FK, claim_id FK`, PK(theme_id, claim_id). A claim belongs to one **active** theme at a time (enforced in code, see `UPDATE_WORKFLOW.md`).

## decisions (audit log, append-only)
`id INTEGER PK AUTOINCREMENT, run_id FK, theme_id TEXT NULL, action TEXT (approve|reject|merge|split|rename|lock|reopen_claim|retry_stage), before_json TEXT, after_json TEXT, note TEXT NULL, created_at TEXT`. No UPDATE/DELETE allowed by code (except cascade on run delete).

## run_events
`id INTEGER PK, run_id FK, stage TEXT, level TEXT, message TEXT, provider TEXT NULL, created_at TEXT` — progress + diagnostics; no transcript text.

## llm_usage
`id INTEGER PK, run_id FK, stage TEXT, provider TEXT, model TEXT, prompt_tokens INTEGER, completion_tokens INTEGER, ok INTEGER, latency_ms INTEGER, created_at TEXT` — feeds the AI Disclosure estimate.

## briefs
`run_id PK FK, markdown TEXT, json TEXT, generated_at TEXT`.

## Derived (computed, never stored)
Unique participants per theme = `COUNT(DISTINCT participant_id)` over verified claims in the theme. Share = that / `total_interviewees` (interviews with status `ready` only; `too_short` interviews are excluded from the denominator and listed in the brief).

## Cascade
Deleting a run deletes all rows referencing it (`ON DELETE CASCADE`).
