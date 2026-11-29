# TRD — Technical Requirements

Related: `SYSTEM_ARCHITECTURE.md`, `TECH_STACK.md`, `PERFORMANCE_BUDGET.md`, `SECURITY.md`.

## Functional-technical requirements
| ID | Requirement |
|---|---|
| T1 | Runtime models must be free-tier or open-weight only. No paid key may be required to run the demo. |
| T2 | All LLM output is JSON validated against a schema; invalid output is retried ≤ 2 times, then that chunk is marked failed. |
| T3 | Counts and percentages are computed in Python/SQL (`COUNT(DISTINCT participant_id)`), never by an LLM. |
| T4 | A quote is "verified" only if its normalized text is an exact substring of that participant's normalized transcript; store char offsets into the **scrubbed** transcript. |
| T5 | PII scrubbing runs locally before any external API call. |
| T6 | Provider failover order: Gemini → Groq → OpenRouter `:free` → Ollama (if configured). Failover on HTTP 429/5xx/timeout. |
| T7 | Pipeline is resumable per stage; run state persisted after each stage. |
| T8 | Review decisions are persisted immediately and idempotent (`UPDATE_WORKFLOW.md`). |
| T9 | Runs auto-delete after `RUN_TTL_HOURS` (default 24h) or on user request. |
| T10 | Per-run token and call counters stored for the AI Disclosure Statement. |

## Non-functional
- 12 text interviews to review gate ≤ 4 min on free tier (target; `PERFORMANCE_BUDGET.md`).
- Review UI interactions < 200 ms (local state + optimistic update).
- Respect Groq free limits: chunk ≤ 2,500 tokens, token bucket under 8,000 TPM (verify current limits in console).
- Latest Chrome/Firefox/Safari; usable at 375 px width.
- No secrets in repo, logs or client bundle.

## Constraints
Team of 2, ~18 days, $0 budget, online-only, English UI and interviews.

## Technically out of scope
Auth/accounts, WebSockets (polling is enough), vector DB, job queue (single in-process worker), tenant isolation beyond run tokens.
