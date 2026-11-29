# CODING STANDARDS

Related: `PROJECT_STRUCTURE.md`, `../../AGENTS.md`, `../quality/TESTING_STRATEGY.md`.

## General
- Small functions, one responsibility; no dead code; no commented-out blocks; no TODO without a `TASK_TRACKER.md` id.
- Names describe domain terms from docs (`verified`, `participant_id`, `theme`).
- Never use `print`; use the logger (`OBSERVABILITY.md`).

## Python (backend)
Python 3.11, type hints everywhere, Pydantic models at boundaries, `ruff` + `black`, `pytest`. SQL via parameterized queries only (no string-formatted SQL). Pure functions for verification/counting (no I/O) so they are unit-testable. No global mutable state except the provider cooldown map (guarded by a lock).

## TypeScript (frontend)
`strict: true`, ESLint + Prettier, functional components, no `any`, API types in `lib/types.ts` mirroring `API_SPECIFICATION.md`. All colors/spacing from CSS variables/Tailwind theme mapped to tokens; no hard-coded hex in components. All user-visible strings in one `copy.ts` for easy review.

## API
Return documented error shape; never leak stack traces; status codes as in `API_SPECIFICATION.md`.

## Git
Branches `feat/T-0xx-short-name`; commits `T-0xx: message`; PR template ticks: tests, docs, changelog, no secrets.

## Prompts
Live in `llm/prompts/*.md`; changes need a note in `CHANGELOG.md` and a re-run of the benchmark test.

## Tests
New logic needs a unit test; bug fix needs a regression test (`BUG_TRACKING.md`).
