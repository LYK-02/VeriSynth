# UPDATE WORKFLOW

Related: `../architecture/DATABASE_SCHEMA.md`, `../architecture/API_SPECIFICATION.md`, `../memory/MEMORY_UPDATE.md`, `../quality/EDGE_CASES.md`.
Actor for all updates: the run owner (anyone holding the run token). No other roles in MVP.

| Operation | What changes | Why | Initiated by | Validation | DB change | Frontend sync | On failure | History | Rollback |
|---|---|---|---|---|---|---|---|---|---|
| Approve/Reject theme | `themes.status` | founder judgment | S4 buttons / A, R keys | theme active, `expected_version` matches, note ≤ 280 | update theme + insert decision (1 txn) | optimistic UI; reconcile with response | revert optimistic state; toast; retry allowed | `decisions` | Undo (8 s) = compensating decision back to `proposed`; blocked after lock |
| Rename theme | `themes.title` | clarity | inline edit | 3–80 chars, version | update + decision | same | same | yes | rename again |
| Merge themes | new theme; sources → `merged` w/ `merged_into`; claims relinked | combine duplicates | S4 merge modal | ≥ 2 distinct active themes, versions | single txn: create, relink, mark, decision | refetch review payload | txn rolls back fully | yes | Undo within 8 s: restore sources (compensating txn) |
| Split theme | theme → `split`; new themes with claim subsets | separate distinct ideas | S4 drawer | ≥ 2 groups, claims ⊂ theme, disjoint | single txn | refetch | rolls back | yes | Undo within 8 s |
| Lock review | `runs.state=locked`, `locked_at` | freeze evidence for brief | **Lock** button | 0 `proposed` themes; state `awaiting_review` | update + decision | navigate to S5 | stays `awaiting_review` | yes | none in MVP (start new run) |
| Retry stage | stage rerun | recover from failure | S3 Retry | state `failed_retryable` | delete stage-derived rows, rerun | polling | remains failed with reason | `run_events` | n/a |
| Delete run | all rows | privacy | Delete button | token valid | cascade | redirect `/` | error banner | none (by design) | none |

## Conflict detection
Every mutation sends `expected_version`. Server compares; mismatch → 409 `VERSION_CONFLICT`; UI refetches and toasts.

## Duplicate prevention
`Idempotency-Key` header stored in memory (60 s) per run; repeats return the original response. Buttons disable while a request is in flight.

## Concurrent updates
SQLite writes serialized (WAL + busy timeout 5 s). Two tabs: last valid version wins; the other gets 409.

## Failure recovery
Transaction rollback guarantees theme/claim consistency. On server restart mid-pipeline, the run resumes from the last persisted stage when the user presses Retry (state is `failed_retryable`, reason `INTERRUPTED`).
