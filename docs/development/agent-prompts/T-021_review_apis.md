# T-021 — Review Gate APIs (server-enforced human checkpoint)
```
Read AGENTS.md, docs/architecture/API_SPECIFICATION.md, docs/project-management/UPDATE_WORKFLOW.md, docs/quality/ERROR_HANDLING.md, docs/quality/SECURITY.md, docs/design/VALIDATION_RULES.md.
Task: implement src/backend/api/* routers and main.py exactly per API_SPECIFICATION.md (no extra endpoints): health, runs (create/get/delete/start/retry), interviews, review payload, decision, merge, split, rename, lock, brief (stub until T-024), audit, usage, demo/benchmark.
Requirements: X-Run-Token check with constant-time compare against token_hash (wrong token -> RUN_NOT_FOUND); documented error shape; expected_version optimistic locking -> VERSION_CONFLICT; Idempotency-Key (60s per run); every decision/merge/split/lock is ONE transaction that also inserts the decisions row; lock fails with UNDECIDED_THEMES; GET brief fails with NOT_LOCKED; rate limits per API_SPECIFICATION; CORS allow-list from env; security headers.
Tests (API level): every endpoint happy + error path; NOT_LOCKED; UNDECIDED_THEMES; VERSION_CONFLICT; idempotent repeat returns same response; wrong token; merge/split validation; undo = compensating decision creating a new audit row; delete run removes all rows.
Run pytest, show output.
```
