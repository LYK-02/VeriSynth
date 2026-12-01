---
trigger: always_on
description: Always read MEMORY.md before starting work and append a verified newest-first entry to MEMORY.md after every completed or paused task.
---

## MEMORY.md

`MEMORY.md` at the repository root tracks VeriSynth's **development task memory**. Do not confuse it with `docs/memory/MEMORY_SYSTEM.md`, which specifies the runtime SQLite per-run schema.

### Before starting
1. Read `MEMORY.md` (at least the newest entries below `---`) alongside `AGENTS.md` to catch recent architectural decisions, gotchas, and next tasks.

### After every task or code change
1. **Newest first:** Prepend one entry directly below the `---` divider under `## Entry template` in `MEMORY.md`. Never alter or remove older entries unless fixing a factual error.
2. **Exact template fields:**
   - Heading: `## YYYY-MM-DD HH:MM TZ — <Task ID or short title>` (always include an explicit timestamp with timezone, e.g. `IST (+0530)`).
   - `- **Status:** done | in-progress | blocked`
   - `- **Who / Tool:** <teammate / AI agent + human-readable model name / loaded skills>`
   - `- **What:** <what was built or changed; exact file paths>`
   - `- **Why:** <goal, root cause fixed, or decision ID (e.g. D-007, D-015)>`
   - `- **How:** <implementation approach, architecture choices, constraints>`
   - `- **Verification:** <commands/tests/checks run AFTER the final edit and real observed output, or "not run" + reason>`
   - `- **Gotchas / Next:** <open questions, edge cases, what the next session should know>`
3. **Verified facts only:** Record only files you actually read or edited and command outputs you directly observed in this session (`gravitas` invariant). Never claim passing checks that were not re-run after your last edit.
4. **No secrets or PII:** **Never** write API keys, `.env` values, raw interview transcripts, prompts/completions, tokens, or personal data into `MEMORY.md`.
5. **Accompanying updates & granular commits:**
   - Also update affected docs, `CHANGELOG.md` (newest first), `TASK_TRACKER.md` (when task status changes), and `graphify-out/` (`graphify update .` when code changed).
   - Commit `MEMORY.md` in granular logical commits (never `git add .` or `git add -A`) after verifying `git diff` has no secrets, and **ask the user before running `git push` to GitHub (`origin`)**.
