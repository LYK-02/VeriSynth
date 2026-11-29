# APP FLOW (routes and navigation)

Related: `USER_FLOWS.md`, `UI_UX_SPECIFICATION.md`, `STATE_MANAGEMENT.md`.

| Route | Screen | Entry | Exits |
|---|---|---|---|
| `/` | S1 Landing | direct | `/new`, benchmark → `/runs/{id}/processing` |
| `/new` | S2 New Run | S1 | `/runs/{id}/processing` |
| `/runs/{id}/processing` | S3 Processing | S2, S1 | `/runs/{id}/review` (auto when ready), failure panel |
| `/runs/{id}/review` | S4 Review Gate | S3 | `/runs/{id}/brief` (after lock) |
| `/runs/{id}/brief` | S5 Final Brief | S4 | download, `/runs/{id}/audit` |
| `/runs/{id}/audit` | S6 Audit Log | S4, S5 | back |
| `/expired` | S7 Expired / Not found | invalid run | `/` |

## Guards
- Run access = run id + token (query `t` on first load → `sessionStorage`; sent as `X-Run-Token`).
- `/review` redirects to `/processing` if state is before `awaiting_review`; `/brief` redirects to `/review` if not locked.
- Invalid/expired id or token → `/expired`.

## Global elements
Header: wordmark, "Free models only" badge, **Delete run** (inside a run). Footer: Responsible AI link (modal), repo link.
