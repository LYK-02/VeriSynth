# ERROR HANDLING

Related: `../architecture/API_SPECIFICATION.md`, `EDGE_CASES.md`, `OBSERVABILITY` in `../operations/OBSERVABILITY.md`.

## Error shape
`{ "error": { "code", "message", "retryable" } }`. Messages are plain language, no stack traces, no provider internals.

## Codes
| Code | HTTP | Retryable | User message (summary) |
|---|---|---|---|
| VALIDATION_ERROR | 422 | no | Field-specific message |
| CONSENT_REQUIRED | 400 | no | Please accept the privacy notice |
| FILE_TYPE / FILE_TOO_LARGE | 415 / 413 | no | Unsupported or too large |
| LIMIT_INTERVIEWS / NOT_ENOUGH_INTERVIEWS | 400 | no | Need 5–25 interviews |
| RUN_NOT_FOUND / RUN_EXPIRED | 404 / 410 | no | Run missing or expired |
| RUN_STARTED / ALREADY_STARTED | 409 | no | Already started |
| NOT_READY / NOT_LOCKED | 409 | no | Finish the previous step |
| VERSION_CONFLICT | 409 | yes (after refetch) | Updated elsewhere — refreshed |
| UNDECIDED_THEMES | 409 | no | Decide all themes first |
| MERGE_INVALID / SPLIT_INVALID / THEME_NOT_ACTIVE | 422 / 409 | no | Explain rule |
| PROVIDER_UNAVAILABLE | 503 | yes | Models are busy; try again |
| RATE_LIMITED | 429 | yes | Slow down (Retry-After) |
| INTERRUPTED | 503 | yes | Run was interrupted; retry stage |
| INTERNAL | 500 | maybe | Something went wrong; id for report |

## Pipeline errors
Per-stage failure sets `runs.failed_stage` + `error_code`; partial results are kept; retry deletes only that stage's derived rows.

## UI handling
`ErrorBanner` shows message + action (Retry/Start over/Fix input). Never show raw JSON. Log client errors to console only (no remote tracking).

## Principle
Fail visibly and safely: when verification or a provider fails, the app shows less evidence, never fabricated evidence.
