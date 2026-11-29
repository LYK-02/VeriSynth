# EDGE CASES

Related: `ERROR_HANDLING.md`, `TESTING_STRATEGY.md`, `../design/FEATURE_WHY_WHAT_HOW.md`.
Format: case → expected behavior → recovery.

| # | Case | Expected behavior | Recovery |
|---|---|---|---|
| E1 | Invalid/overlong hypothesis | inline error, Start disabled | fix text |
| E2 | Fewer than 5 ready interviews | Start disabled with "N of 5" | add more |
| E3 | Binary/unsupported file or wrong extension | row error `FILE_TYPE` | remove/replace |
| E4 | Empty or < 150-word interview | status `too_short`; excluded from denominator; listed in brief | add detail |
| E5 | Duplicate file (same content hash) | warning; allow remove | remove |
| E6 | Notes without speaker labels | treat all as `unknown` speaker; verify against full text; note in method | label if possible |
| E7 | Two participants with similar names / speaker mix | participant ids come from file labels only; LLM cannot invent ids (unknown ids dropped) | fix labels |
| E8 | LLM returns invalid JSON | repair retry ×2 → next provider → chunk failed | Retry stage |
| E9 | LLM paraphrases a quote | verification fails → Unverified tray, not counted | none needed |
| E10 | LLM hallucinated claim/theme ids | dropped + logged | none |
| E11 | One participant dominates a theme | unique-participant count prevents inflation | — |
| E12 | All claims unverified | S4 empty state with explanation | add detail / start over |
| E13 | Provider 429/5xx/timeout | failover + UI note | automatic |
| E14 | All providers down | `failed_retryable` | Retry later; Ollama fallback if configured |
| E15 | Server restart mid-run | state `failed_retryable` (`INTERRUPTED`) | Retry resumes stage |
| E16 | Double-click Approve / duplicate request | idempotency key + disabled button | — |
| E17 | Two tabs edit same theme | 409 `VERSION_CONFLICT` → refetch | repeat action |
| E18 | Lock with undecided themes | `UNDECIDED_THEMES` | decide remaining |
| E19 | Undo after lock | disabled | start new run |
| E20 | Expired run / wrong token | `/expired` | new run |
| E21 | Network drop during upload/mutation | retry button; mutations are idempotent | retry |
| E22 | Large input (25 × 20k words) | chunking; processing time warning; token bucket pacing | wait/retry |
| E23 | Daily free quota exhausted | failover; if all exhausted, message "free quota used — try later" | wait |
| E24 | Rate limit by app (spam) | 429 `RATE_LIMITED` | wait |
| E25 | SQLite locked | busy timeout 5 s then 503 retryable | retry |
| E26 | Browser back/refresh during processing | state re-fetched from server | — |
| E27 | Mobile small screen on S4 | list → full-screen evidence view | — |
| E28 | Prompt injection inside a transcript ("ignore instructions…") | system prompt marks transcript as data; output schema-validated; verification is code, so injected text cannot add counts | none |
| E29 | PII not caught by scrub (unlisted name) | disclosed limit; consent text; synthetic demo data | user removes |
| E30 | Brief generation fails or contains unverifiable string | regenerate section → fall back to deterministic template | automatic |
| E31 | Deploy cold start (free host) | S3 shows "waking up server" after 5 s | wait |
| E32 | Data corruption / DB file lost | run expired view; no cross-run dependency | new run |
