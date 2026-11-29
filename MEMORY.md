# MEMORY

Task-by-task coding and engineering memory for developers and AI agents working on VeriSynth.
Newest entries first. Update this file **after every task** before asking to push to GitHub (`AGENTS.md`).

> [!NOTE]
> This file tracks **development task memory** (what was done, why, how, when, and verification results).
> For VeriSynth's **application runtime memory** specification (SQLite per-run data), see [docs/memory/MEMORY_SYSTEM.md](docs/memory/MEMORY_SYSTEM.md).

## Rules
1. Add one entry at the top (below the template) after completing or pausing any task.
2. Always include an explicit timestamp with timezone (`YYYY-MM-DD HH:MM TZ`).
3. Only record verified facts: exact files changed, commands actually run, and observed results.
4. **Never** write secrets, API keys, `.env` values, raw interview transcripts, prompts/completions, or PII here.

## Entry template
```markdown
## YYYY-MM-DD HH:MM TZ — <Task ID or short title>
- **Status:** done | in-progress | blocked
- **Who / Tool:** <teammate / AI agent + human-readable model name>
- **What:** <what was built or changed; exact file paths>
- **Why:** <goal, problem solved, or decision ID (e.g. D-007)>
- **How:** <implementation approach, architecture choices, constraints>
- **Verification:** <commands/tests/checks run and real output, or "not run" + reason>
- **Gotchas / Next:** <open questions, edge cases, what the next session should know>
```

---

## 2026-11-29 19:49 IST (+0530) — Enforce granular commits and push confirmation
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Updated `AGENTS.md`, `docs/development/agent-prompts/00_START_HERE.md`, `docs/development/CONTRIBUTING.md`, `docs/development/IMPLEMENTATION_PLAN.md`, `docs/quality/ACCEPTANCE_CRITERIA.md`, `MEMORY.md`, and `CHANGELOG.md` to forbid bulk `git add .` commits, require separate granular logical commits, commit locally without asking, and ask the user before `git push`.
- **Why:** Keep git history clean and count each logical change individually toward GitHub contributions, while ensuring remote pushes only run with user confirmation.
- **How:** Replaced `"in the same commit"` / `"commit and push"` wording with explicit granular staging rules (never `git add .` or `git add -A`) and a separate user-confirmed `git push` step across `AGENTS.md` and prompt/workflow checklists.
- **Verification:** Reviewed `git diff` across all 7 edited files (no secrets) and committed them in separate logical commits locally without pushing.
- **Gotchas / Next:** Remember to run `git add <files>` and `git commit -m "..."` as separate standalone commands (avoiding `&&` or `-C`) so prefix-based approval works smoothly when committing, and always ask the user before running `git push`.

## 2026-11-29 19:45 IST (+0530) — Add post-task GitHub push rule
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Added the post-task GitHub commit-and-push rule to `AGENTS.md`, `docs/development/agent-prompts/00_START_HERE.md`, `docs/development/CONTRIBUTING.md`, `docs/development/IMPLEMENTATION_PLAN.md`, `docs/quality/ACCEPTANCE_CRITERIA.md`, `MEMORY.md`, and `CHANGELOG.md`.
- **Why:** Ensure every completed task is not only documented in `MEMORY.md`, `CHANGELOG.md`, and `TASK_TRACKER.md`, but also committed and pushed to GitHub (`origin`) so teammates and remote history stay up to date.
- **How:** Updated `Engineering rules` and `Definition of done (per task)` in `AGENTS.md`, both prompt templates in `00_START_HERE.md`, and matching checklists in `CONTRIBUTING.md`, `IMPLEMENTATION_PLAN.md`, and `ACCEPTANCE_CRITERIA.md`, guarding pushes with verification and no-secrets checks.
- **Verification:** Reviewed `git diff` across all modified markdown files (no secrets, no code/schema drift); committing and pushing to `origin`.
- **Gotchas / Next:** Remember `CONTRIBUTING.md` branch workflow (`feat/T-0xx-name`) for feature tasks—push to the task's remote branch on `origin` (or `main` when working directly on docs/setup) and never commit `.env` or secrets.

## 2026-11-29 19:41 IST (+0530) — Consolidate `.agent/skills` into `.agents/skills`
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Moved all 27 skill folders from `.agent/skills/` into `.agents/skills/` and removed the empty `.agent/skills/` and `.agent/` directories.
- **Why:** Consolidate workspace skills under the single `.agents/skills/` directory already used by `.agents/rules/`, `.agents/workflows/`, and the other installed skills (`context7-cli`, `context7-mcp`, `find-docs`, `gravitas`).
- **How:** Checked for name collisions (none across the 27 moved and 4 existing skill folders), moved with `mv -n .agent/skills/* .agents/skills/`, and removed empty directories with `rmdir`.
- **Verification:** `rmdir` exited 0 (confirming `.agent/` is completely removed and had no hidden files); `ls -la /home/laik/VeriSynth/.agents/skills` confirmed 31 skill folders present; `git status --short` verified clean state.
- **Gotchas / Next:** Notice `skills-lock.json` only tracks the 4 skills originally installed via CLI (`context7-cli`, `context7-mcp`, `find-docs`, `gravitas`); the 27 moved skills are local folders under `.agents/skills/` and remain untracked by `skills-lock.json`.

## 2026-11-29 19:30 IST (+0530) — Setup task-by-task coding memory (`MEMORY.md`)
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Created `MEMORY.md` at repo root and wired the post-task memory rule into `AGENTS.md`, `docs/development/agent-prompts/00_START_HERE.md`, `docs/development/CONTRIBUTING.md`, `docs/architecture/PROJECT_STRUCTURE.md`, `docs/development/IMPLEMENTATION_PLAN.md`, `docs/quality/ACCEPTANCE_CRITERIA.md`, `README.md`, and `CHANGELOG.md`.
- **Why:** `docs/memory/` only specifies VeriSynth's runtime SQLite run-memory (`D-008`) and does not track coding-session progress. Adding root `MEMORY.md` gives human teammates and future AI coding agents a persistent log of what changed, why, how, and when across tasks.
- **How:** Placed `MEMORY.md` at repo root matching existing uppercase root docs (`README.md`, `AGENTS.md`, `CHANGELOG.md`, `TASK_TRACKER.md`), using newest-first ordering like `CHANGELOG.md`, and updated `AGENTS.md` (Engineering rules + Definition of done) and `00_START_HERE.md` prompts so every future task records an entry before finishing.
- **Verification:** Read all updated files and ran `git status` / `grep` checks to confirm references and doc count consistency (`README.md` index updated from 47 to 48 files). No application code or tests exist yet (`src/` and `tests/` empty).
- **Gotchas / Next:** Do not confuse root `MEMORY.md` (engineering task log) with `docs/memory/` (runtime SQLite run-memory spec). Next task in `TASK_TRACKER.md` is `T-001` (human verifies free models/limits in provider consoles, then agent updates `DECISIONS.md` D-007 and `.env.example`/`ENVIRONMENT.md`).
