# CONTRIBUTING (team of 2 + AI agents)

Related: `CODING_STANDARDS.md`, `../../AGENTS.md`, `../project-management/DECISIONS.md`.

1. Pick a task from `TASK_TRACKER.md`; mark ◐ with your initial.
2. Branch `feat/T-0xx-name`; make small, granular commits per logical unit (never bulk-stage with `git add .`).
3. Before PR / after each task: run tests/lint; update docs + `CHANGELOG.md` + `MEMORY.md`; verify no secrets; commit locally in separate logical commits, then ask the user before running `git push` to GitHub (`origin`).
4. The other teammate reviews: check against `ACCEPTANCE_CRITERIA.md`, design tokens, no secrets.
5. Merge to `main`; `main` must always run the benchmark flow.
6. Disagreements on scope/design → add a `DECISIONS.md` entry; the author of the doc decides if blocked > 1 h.
7. **AI-assisted work must be declared:** note in the PR which tool helped; the team keeps the AI Disclosure table (`../delivery/DEMO_GUIDE.md`) current.
8. Public repo hygiene: license file, no secrets, no real interview data.
