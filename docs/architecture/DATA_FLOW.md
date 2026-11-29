# DATA FLOW

Related: `SYSTEM_ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `MEMORY_PRIVACY.md`.

| # | Stage | Input | Processing | Output (persisted) | Leaves server? |
|---|---|---|---|---|---|
| 1 | Ingest | files/paste | validate type/size; decode; assign participant ids | raw text in memory only | No |
| 2 | Scrub | raw text | regex: emails, phones, URLs, IDs; user-supplied names → `[NAME]`; interviewer/interviewee turn parsing | `interviews.scrubbed_text`, `turns` (raw discarded) | No |
| 3 | Transcribe (audio only) | audio ≤ limit | Groq Whisper → text → scrub (stage 2 again) | audio discarded after text saved | **Yes: audio to Groq** (disclosed) |
| 4 | Extract | chunks ≤ 2,500 tokens of scrubbed text + hypotheses | LLM → JSON claims | `claims` (verified=0) | **Yes: scrubbed text** |
| 5 | Verify | claims + turns | normalize and exact-substring check; offsets; speaker check; length check | `claims.verified/verify_reason/offsets` | No |
| 6 | Cluster | verified claims (id, type, summary, participant) — **no counts** | LLM proposes themes mapping claim ids | `themes`, `theme_claims` (status proposed) | **Yes: summaries/quotes** |
| 7 | Recount | themes | SQL counts, weak flags, hypothesis verdicts via rules | derived at read time | No |
| 8 | **Review gate** | founder actions | state `awaiting_review`; decisions append-only | `decisions`, theme statuses | No |
| 9 | Brief | approved themes + verdicts | LLM drafts narrative **from approved data only**; code re-verifies every quoted string and number in the brief | `briefs` | **Yes: approved theme data** |
| 10 | Export | brief | md/json download | — | To user |

## Invariants
- Every number in the UI/brief comes from SQL/Python.
- Every quote in the UI/brief has `verified=1`.
- Rejected themes never appear in the brief except in a "Rejected by founder" appendix (title + reason only).
