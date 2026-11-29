# T-010 — SQLite schema and repositories
```
Read AGENTS.md, docs/architecture/DATABASE_SCHEMA.md, docs/design/VALIDATION_RULES.md, docs/memory/MEMORY_UPDATE.md, docs/memory/MEMORY_RETRIEVAL.md, docs/development/CODING_STANDARDS.md, docs/architecture/PROJECT_STRUCTURE.md.
Task T-010: implement src/backend/db/schema.sql, connection.py (WAL, foreign keys ON, busy timeout 5s) and repositories.py using stdlib sqlite3 and parameterized queries only.
Must include repository functions for: create run (hashed token), add interview/turns, insert claims, themes + theme_claims, append-only decisions, run_events, llm_usage, purge expired runs, cascade delete.
Counting lives ONLY here: unique participants per theme = COUNT(DISTINCT participant_id) over verified claims in active themes; share = / interviews with status 'ready'; weak = share < 0.30 (read threshold from one config constant).
Also implement hypothesis verdict computation as a pure function exactly per VALIDATION_RULES.md (per-participant strongest signal; thresholds as constants).
Write pytest tests: distinct-participant counting (one participant repeating a claim 3 times counts once), weak flag, verdict rules (polite hypothetical never supports; mixed bucket), cascade delete, decisions append-only (no update/delete API exposed), optimistic version check helper.
Do not add API routes or pipeline code. Run pytest and show output.
```
