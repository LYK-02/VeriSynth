# AGENTS.md — Rules for AI coding agents

This repo is documentation-first. Docs are the source of truth. If code and docs disagree, stop and ask, or update the doc via `DECISIONS.md`.

## Before coding
1. **Always use `gravitas` + task-matched `.agents` skills first:** read `.agents/skills/gravitas/SKILL.md` and follow `.agents/rules/skill-orchestrator.md` (`.agents/skills/skill-orchestrator/SKILL.md`) to load every task-relevant skill from `.agents/skills/` before editing.
2. Read: `README.md`, `MEMORY.md`, `docs/planning/PRD.md`, `SCOPE.md`, `docs/architecture/SYSTEM_ARCHITECTURE.md`, `DATABASE_SCHEMA.md`, `API_SPECIFICATION.md`, `docs/design/DESIGN_SYSTEM.md`, `UI_UX_SPECIFICATION.md`, `docs/development/IMPLEMENTATION_PLAN.md`, `TASK_TRACKER.md`.
3. Inspect existing code before editing. Never rewrite working modules without a task.

## Non-negotiable product rules
- **LLMs never count and never produce unverified quotes.** Counts come from SQL/Python; quotes shown only if `claims.verified=1`.
- **The Review Gate cannot be bypassed** (server-enforced: `NOT_LOCKED`, `UNDECIDED_THEMES`).
- **Runtime uses only free-tier/open-weight models.** Never add paid APIs, paid SDK plans or paid keys.
- **PII scrub before any network call.** Never log prompts, completions, transcripts or tokens.
- Every human action writes an append-only `decisions` row.

## Engineering rules
- Follow the architecture, schema and API docs. **Never invent undocumented endpoints, tables, fields, env vars or dependencies.** If one is needed, propose it in `DECISIONS.md` first.
- Follow `DESIGN_SYSTEM.md` exactly: do not change colors, fonts, spacing, radii or component styles.
- Avoid new dependencies; if unavoidable, justify in `DEPENDENCIES.md`.
- Never expose secrets; never commit `.env`; `.env.example` has names only.
- Work in small vertical slices (≤ ~150 lines changed per task) and verify each: run unit tests + the relevant manual check from `ACCEPTANCE_CRITERIA.md`.
- Handle errors using codes in `ERROR_HANDLING.md`; cover edge cases in `EDGE_CASES.md`.
- Model names come from env, never hard-coded.
- After each task / code change: update affected docs, `CHANGELOG.md`, `TASK_TRACKER.md`, and add a newest-first entry to `MEMORY.md` per `.agents/rules/memory.md` (what, why, how, timestamp, files, verification, gotchas/next).
- **Granular commits (never `git add .` or `git add -A`):** stage specific files and commit each logical unit separately (e.g., code, tests, docs/tracker, `MEMORY.md`/`CHANGELOG.md`) after verification and checking `git diff` for no `.env` or secrets. Commit locally without asking; **ask the user before running `git push` to GitHub (`origin`)**.
- Preserve existing behavior; add tests before refactoring.
- **Never claim something works without running it.** Report what you ran and its output. If you could not run it, say so.

## Definition of done (per task)
Code + tests passing + docs updated + task status updated + `MEMORY.md` updated + no new lint errors + acceptance check recorded in the PR/commit message + committed in granular logical commits (push to GitHub after user confirmation).

## When uncertain
Ask the human teammate. Unknown free-tier limits or model names → verify in the provider console and record in `DECISIONS.md` (D-007).
