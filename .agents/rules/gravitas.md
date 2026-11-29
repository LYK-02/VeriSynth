---
trigger: always_on
description: Always read and follow the gravitas skill (.agents/skills/gravitas/SKILL.md) before starting any task.
---

## gravitas

Before starting any coding, debugging, refactoring, review, or repository-changing task:
1. Read `.agents/skills/gravitas/SKILL.md` (and any relevant files in `.agents/skills/gravitas/references/`).
2. Ground before mutating: read target files, callers, and tests before editing.
3. Emit a Policy Record (for multi-file or risky work) and Decision Record (for non-trivial edits) calibrated to blast radius (`direct`, `compact`, `deep`).
4. Stay inside declared task scope (`AGENTS.md` and `TASK_TRACKER.md`).
5. Never exact-retry a failed approach without changing something material.
6. Verify with executable evidence (`./scripts/check.sh`, `pytest`, etc.) after the final edit and report `VERDICT: PASS` or `VERDICT: FAIL` based strictly on observed output.
