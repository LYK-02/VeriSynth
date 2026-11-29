# MEMORY SYSTEM

Related: `MEMORY_UPDATE.md`, `MEMORY_RETRIEVAL.md`, `MEMORY_PRIVACY.md`, `../architecture/DATABASE_SCHEMA.md`.

## Scope decision (D-008)
VeriSynth does **not** need cross-session, cross-user or semantic "AI memory". Adding it would add privacy risk and complexity with no judging benefit. This section documents the **run memory** the app does need, and states clearly what is excluded.

## What is stored (per run)
| Item | Why | Where | Retention |
|---|---|---|---|
| Hypotheses | test beliefs; shown in audit | `hypotheses` | run TTL |
| Scrubbed interview text + turns | verification and evidence display | `interviews`, `turns` | run TTL |
| Claims and verification result | evidence + counts | `claims` | run TTL |
| Themes and membership | review | `themes`, `theme_claims` | run TTL |
| Founder decisions (before/after) | oversight proof | `decisions` | run TTL |
| Run events + LLM usage counts | progress + AI Disclosure | `run_events`, `llm_usage` | run TTL |
| Final brief | deliverable | `briefs` | run TTL |

## Short-term vs long-term
- **Short-term (session):** run id/token in `sessionStorage`; UI selection state.
- **"Long-term":** only the run's rows until TTL (default 24 h) or manual deletion. No profile, no history across runs.

## Explicitly not implemented
Vector index, embeddings, semantic retrieval, user profiles, cross-run learning, storing raw uploads/audio after processing.

## Versioning
Themes and runs carry `version` counters for optimistic concurrency; `decisions` is the history. No document-level version history beyond that.

## Duplicate and conflict handling
- Duplicate interview upload detected by content hash (warn; user can remove).
- Conflicting edits resolved by `expected_version` (`UPDATE_WORKFLOW.md`).
