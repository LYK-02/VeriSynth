# MEMORY RETRIEVAL (how stored state is read)

Related: `MEMORY_SYSTEM.md`, `../architecture/API_SPECIFICATION.md`.

## Principles
No semantic search. Retrieval is by run id with token check, using indexed SQL.

## Read paths
| Need | Query basis | Index |
|---|---|---|
| Review payload | themes + theme_claims + claims (verified=1) grouped, counts via `COUNT(DISTINCT participant_id)` | claims(run_id, verified), claims(run_id, participant_id) |
| Unverified tray | claims where verified=0 | same |
| Hypothesis audit | per-participant strongest signal then thresholds (`../design/VALIDATION_RULES.md`) | claims(run_id, hypothesis_id) |
| Audit log | decisions by run, ordered by id, paginated 50 | decisions(run_id, id) |
| Quote context | slice of `scrubbed_text` by offsets ± 300 chars | PK |

## LLM context assembly (what the model is allowed to see)
- Extract: chunk of scrubbed text + hypothesis texts + valid participant ids.
- Cluster: verified claims `(claim_id, type, summary, participant_id)`; **no counts, no raw transcripts**.
- Brief: approved themes with verified quotes only.
Never send: tokens, run ids, raw (unscrubbed) text, other runs' data.

## Access control
Every read requires `X-Run-Token` matching `token_hash` (constant-time compare). Wrong token → `RUN_NOT_FOUND` (no oracle on existence).
