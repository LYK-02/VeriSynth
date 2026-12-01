---
trigger: always_on
description: Automatically select and load task-appropriate skills from .agents/skills/ before starting any task.
---

# Task Skill Orchestrator

Before implementing, debugging, reviewing, or modifying anything in VeriSynth, match the active task to `.agents/skills/` and read every relevant `SKILL.md` (alongside `.agents/skills/gravitas/SKILL.md`). Full VeriSynth task matrix and all-skill inventory live in `.agents/skills/skill-orchestrator/SKILL.md`.

## Automatic Routing Table

| Task / File Pattern | Required `.agents/skills/` to Load | Project Guardrails |
|---|---|---|
| **Any task (always)** | `gravitas`, `code-review-excellence` | Obey `AGENTS.md`; emit Policy & Decision records; verify with real commands before `VERDICT: PASS` |
| **Frontend UI (`T-023`, `T-025`, `T-032`, `src/frontend/**`)** | `frontend-developer`, `frontend-security-coder`, `unslop`, `test-automator` | Strictly preserve `DESIGN_SYSTEM.md` tokens/fonts/radii (`unslop` runs in Polish mode only); no `dangerouslySetInnerHTML`; counts from API only |
| **Backend API / DB (`T-024`, `T-026`, `T-031`, `src/backend/api/**`, `src/backend/db/**`)** | `backend-architect`, `api-design-principles`, `architecture-patterns`, `error-handling-patterns`, `backend-security-coder`, `test-automator` | Keep SQLite (`D-002`), undocumented endpoint/table ban, error codes in `ERROR_HANDLING.md`, atomic `decisions` audit rows |
| **LLM Pipeline / Prompts (`T-024`, `src/backend/llm/**`, `src/backend/pipeline/**`)** | `ai-engineer`, `prompt-engineering-patterns`, `llm-evaluation` | Free/open-weight models only; env model names; deterministic verification in Python & counts in SQL (`D-001` no LangChain) |
| **Security / Privacy / Auth / Deps / Deploy (`T-026`, `src/backend/security/**`, `scripts/**`)** | `backend-security-coder`, `frontend-security-coder`, `auth-implementation-patterns`, `secrets-management`, `sast-configuration`, `security-auditor`, `security-scanning-security-dependencies`, `security-scanning-security-hardening`, `threat-modeling-expert` | Never log transcripts/prompts/tokens; never commit `.env`; PII scrub before network calls |
| **Bugfix / Failing Test / Regression** | `debugger`, `test-automator`, plus matching domain skills above | Never exact-retry a failed approach without changing something material |
| **Refactoring / Structure Cleanup** | `code-refactoring-refactor-clean`, `code-review-excellence` | Keep existing tests green first; small vertical slices |
| **Library Docs / Audio ML / Complex Git** | `find-docs`, `context7-cli`, `context7-mcp` (docs); `ml-engineer` (`T-031`); `git-advanced-workflows` (git) | Justify any unavoidable dependency in `DEPENDENCIES.md` first |

## Resolution Protocol
1. Identify the active task (`TASK_TRACKER.md` ID or file scope).
2. Load `gravitas` plus all matching domain skills from the table above (read their `SKILL.md` before mutating code).
3. Resolve any conflict in favor of `AGENTS.md`, `DESIGN_SYSTEM.md`, and `DECISIONS.md` (project rules always win over generic skill templates).
4. After edits, verify using `test-automator`, `code-review-excellence`, and `gravitas` checks (`./scripts/check.sh`, frontend checks/Playwright, `graphify update .`), then update `MEMORY.md` per `.agents/rules/memory.md`.
