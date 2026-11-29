# IMPLEMENTATION PLAN (Nov 29 → Dec 17, 2026)

Related: `../../TASK_TRACKER.md`, `../planning/SCOPE.md`, `PERFORMANCE_BUDGET.md`. Team of 2 (A backend/pipeline, B frontend/design/docs). Today = Nov 29.

## Milestones
| Date | Milestone | Exit check |
|---|---|---|
| Dec 1 | Env verified, repo + schema + fixtures skeleton | T-001..T-003 done; model names recorded |
| Dec 5 | Text pipeline to verified claims on benchmark | `pytest tests/backend` green; fake quote rejected |
| Dec 9 | Clustering + review APIs; S2/S3 UI | Create run → reaches `awaiting_review` locally |
| Dec 12 | Full text flow: review gate → locked brief | Benchmark end-to-end in browser, no manual DB edits |
| Dec 13 | **MVP freeze** (feature cut-off) | Scope list in `SCOPE.md` ticked |
| Dec 15 | Deployed on free hosts; stopwatch trial done | Public URL passes `ACCEPTANCE_CRITERIA.md` |
| Dec 16 | Video + docs sections written | Devpost draft saved |
| Dec 17 | Submit; verify submission as a logged-out user | Confirmation screenshot saved |
| Dec 18 | Buffer only (deadline 5 PM Paris) | — |

## Daily rhythm
Morning: sync 10 min + pick tasks. Each task = branch → small granular commits → other person reviews within 4 h. End of day / after each task: update `TASK_TRACKER.md`, `CHANGELOG.md`, `MEMORY.md`, commit each logical unit separately (no `git add .`), and ask the user before pushing to GitHub.

## Build order (vertical slices)
1. Schema + repositories + counting functions with tests (counts first: they define trust).
2. Ingest → scrub → turns.
3. Router + extract (mock provider first, then real).
4. Verify (+ tests with planted fakes).
5. Cluster + recount + hypothesis rules.
6. APIs for review actions with versioning/idempotency.
7. UI: tokens → S2 → S3 → S4 → S5/S6.
8. Brief generation with code re-verification and template fallback.
9. Deploy early (Dec 9–12), then iterate on the live URL.
10. Audio, follow-up questions, landing page last.

## Risks and mitigations
| Risk | Mitigation |
|---|---|
| Free-tier limit/model change mid-build | Env-driven models, failover, Ollama fallback, check consoles Dec 1 and Dec 12 |
| Review UI takes longer than planned | Cut Split first (keep Approve/Merge/Reject) |
| Free host cold starts/ephemeral disk | Benchmark one-click reload; TTL design already assumes ephemeral data |
| Extraction quality weak | Tighten prompt, smaller chunks, show Unverified tray honestly; measure on benchmark |
| Teammate unavailable | Docs are the contract; tasks are small and independent |
| Time-saved claim unmeasured | Run trial Dec 13–15; if not done, report only measured pieces |
