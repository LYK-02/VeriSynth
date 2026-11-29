# STATE MANAGEMENT

Related: `APP_FLOW.md`, `API_SPECIFICATION.md`, `DATABASE_SCHEMA.md`, `UPDATE_WORKFLOW.md`.

## Server state (source of truth)
SQLite tables; run `state` machine in `SYSTEM_ARCHITECTURE.md`. Pipeline worker updates state after each stage in a transaction. Review state is only changed through decision endpoints.

## Client state (Next.js)
| State | Where | Notes |
|---|---|---|
| Run id + token | `sessionStorage` | Cleared on delete/expiry; never in localStorage or URL after first load |
| Server data (run, review payload, audit) | fetch layer with cache keyed by run id (SWR or React Query — pick one, see `DEPENDENCIES.md`) | Revalidate on focus; poll during processing |
| Form drafts (S2) | React state | Lost on refresh (acceptable; uploads are server-side) |
| Selected theme, modals, drawers | React state / URL param `?theme=` | URL param enables back button |
| Optimistic decisions | local overlay on cached review payload | Roll back on error; reconcile with server response |
| Undo buffer | in-memory, 8 s | Undo issues a compensating decision (new audit row), never deletes history |

## Polling
Processing: 2 s for 60 s then 4 s. Review: no polling; refetch on focus and after each mutation.

## Concurrency
`expected_version` on every mutation; on `VERSION_CONFLICT` refetch and show toast.

## Error state
Single `ErrorBanner` fed by API error `code`; retryable errors show Retry. See `ERROR_HANDLING.md`.
