# AGENT PROMPTS — how to use

Copy one prompt file per session into your AI coding agent (Claude Code, Cursor, etc.) with the repo open. One task per session. Related: `../../../AGENTS.md`, `../IMPLEMENTATION_PLAN.md`, `../../../TASK_TRACKER.md`.

## Order
T-001 (human) → T-010 → T-011/012 → T-013 → T-016 → T-014 → T-015 → T-020 → T-021 → T-017/022 → T-023 → T-024/025 → T-026 → T-030 → T-033 → REVIEW.
(T-016 fixtures should exist before T-014/T-015 tests.)

## Universal session starter (paste before any task prompt if the agent has no context)
```
You are working in the VeriSynth repo. Always activate gravitas (.agents/skills/gravitas/SKILL.md) and the Task Skill Orchestrator (.agents/rules/skill-orchestrator.md / .agents/skills/skill-orchestrator/SKILL.md) so every task-relevant .agents/skills/ skill is loaded before doing any task. Read AGENTS.md and MEMORY.md first and obey AGENTS.md. Docs are the source of truth. Do not invent endpoints, tables, env vars, dependencies or design tokens. Work in small steps. After coding: run tests/lint, show the real output, update affected docs + CHANGELOG.md + TASK_TRACKER.md + MEMORY.md (what, why, how, timestamp, verification). Never use git add .; stage specific files into small logical commits after verifying no secrets, then ask the user before running git push to GitHub (origin). Never claim something works unless you ran it. If a doc and your plan conflict, stop and ask.
```

## Universal end-of-task check (paste after the agent says it's done)
```
Verify your own work: 1) confirm gravitas invariants and verification VERDICT (PASS/FAIL) with real output; 2) list every file you changed; 3) run the tests and paste the output; 4) check each acceptance item for this task in docs/quality/ACCEPTANCE_CRITERIA.md and say pass/fail/not-run with evidence; 5) confirm no secrets, no new undocumented dependency, no hard-coded model names; 6) confirm MEMORY.md was updated with what, why, how, timestamp, and verification output; 7) confirm changes were committed in granular logical commits (no bulk git add .) and ask the user before pushing to GitHub (origin); 8) list anything you were unsure about.
```

## Human review rule
After each task, a teammate reads the diff and runs the feature once by hand before merging.
