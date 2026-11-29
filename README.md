# VeriSynth

**Interview synthesis you can verify.** Upload 5–25 customer-discovery interviews (audio, transcripts or notes) plus 2–3 hypotheses. VeriSynth extracts pains and objections with verbatim quotes, **verifies every quote and counts unique participants in code (the LLM never counts)**, then pauses at a **Founder Review Gate** where the founder approves, merges, splits or rejects each theme before a decision brief is produced.

Built for the **HETIC AI Agents for Founders Challenge 2026** (online; submission deadline Dec 18 2026, 5:00 PM Paris time; internal target: submit Dec 17).

## Status
Documentation phase complete. No application code yet. Start with `AGENTS.md`, then `docs/development/IMPLEMENTATION_PLAN.md`.

## One-paragraph architecture
Next.js (TypeScript) frontend → FastAPI backend → SQLite. Pipeline stages: ingest → PII scrub → transcribe (Groq Whisper) → extract claims (free LLM, JSON) → deterministic verify → cluster themes (free LLM proposes, code recounts) → **human checkpoint** → brief. Runtime models are free-tier/open-weight only, with provider failover (Gemini → Groq → OpenRouter `:free` → Ollama).

## Documentation index (48 files, all drafted)
| # | File | Location | Purpose |
|---|---|---|---|
| 1 | README.md | / | This index |
| 2 | PRD.md | docs/planning | Product requirements |
| 3 | TRD.md | docs/planning | Technical requirements |
| 4 | SCOPE.md | docs/planning | MVP boundaries |
| 5 | USER_PERSONAS.md | docs/planning | Who uses it |
| 6 | USER_FLOWS.md | docs/planning | End-to-end user journeys |
| 7 | APP_FLOW.md | docs/planning | Screen/route navigation |
| 8 | SYSTEM_ARCHITECTURE.md | docs/architecture | Components and boundaries |
| 9 | TECH_STACK.md | docs/architecture | Chosen tech and why |
| 10 | DATABASE_SCHEMA.md | docs/architecture | Tables and constraints |
| 11 | API_SPECIFICATION.md | docs/architecture | REST endpoints |
| 12 | PROJECT_STRUCTURE.md | docs/architecture | Repo layout |
| 13 | DATA_FLOW.md | docs/architecture | Data through the pipeline |
| 14 | DESIGN_SYSTEM.md | docs/design | "Paper Trail" tokens/components |
| 15 | UI_UX_SPECIFICATION.md | docs/design | Screen-by-screen spec |
| 16 | FEATURE_SPECIFICATIONS.md | docs/design | Feature table spec |
| 17 | FEATURE_WHY_WHAT_HOW.md | docs/design | Feature rationale and mechanics |
| 18 | STATE_MANAGEMENT.md | docs/design | Frontend/backend state |
| 19 | VALIDATION_RULES.md | docs/design | Input + verification rules |
| 20 | AGENTS.md | / | Rules for AI coding agents |
| 21 | IMPLEMENTATION_PLAN.md | docs/development | Day-by-day build plan |
| 22 | CODING_STANDARDS.md | docs/development | Style and conventions |
| 23 | DEPENDENCIES.md | docs/development | Approved packages |
| 24 | ENVIRONMENT.md | docs/development | Env vars and setup |
| 25 | MEMORY_SYSTEM.md | docs/memory | What the app persists |
| 26 | MEMORY_UPDATE.md | docs/memory | How stored state changes |
| 27 | MEMORY_RETRIEVAL.md | docs/memory | How stored state is read |
| 28 | MEMORY_PRIVACY.md | docs/memory | Retention, consent, deletion |
| 29 | UPDATE_WORKFLOW.md | docs/project-management | Update operations |
| 30 | DECISIONS.md | docs/project-management | Decision log |
| 31 | TASK_TRACKER.md | / | Task status |
| 32 | CHANGELOG.md | / | Change history |
| 33 | EDGE_CASES.md | docs/quality | Failure scenarios |
| 34 | ERROR_HANDLING.md | docs/quality | Error model |
| 35 | SECURITY.md | docs/quality | Threats and controls |
| 36 | TESTING_STRATEGY.md | docs/quality | Tests and time-saved trial |
| 37 | BUG_TRACKING.md | docs/quality | Bug process |
| 38 | DEPLOYMENT.md | docs/operations | Free-tier hosting |
| 39 | PRODUCTION_READINESS.md | docs/operations | Go-live checklist |
| 40 | DEMO_GUIDE.md | docs/delivery | Demo video + Devpost submission |
| 41 | PERFORMANCE_BUDGET.md | docs/operations | Latency/token budgets |
| 42 | OBSERVABILITY.md | docs/operations | Logs, metrics, token counts |
| 43 | BACKUP_RECOVERY.md | docs/operations | Recovery plan |
| 44 | INTEGRATION_SPEC.md | docs/architecture | Provider adapters |
| 45 | ACCEPTANCE_CRITERIA.md | docs/quality | Definition of done |
| 46 | KNOWN_ISSUES.md | docs/quality | Known limits |
| 47 | CONTRIBUTING.md | docs/development | Team workflow |
| 48 | MEMORY.md | / | Task-by-task coding memory (what, why, how, timestamp) |

## AI agent task prompts
Ready-to-paste prompts for each build task are in `docs/development/agent-prompts/` (start with `00_START_HERE.md`).

## Reading order for a new agent or teammate
`AGENTS.md` → `PRD.md` → `SCOPE.md` → `SYSTEM_ARCHITECTURE.md` → `DATABASE_SCHEMA.md` → `API_SPECIFICATION.md` → `DESIGN_SYSTEM.md` → `UI_UX_SPECIFICATION.md` → `IMPLEMENTATION_PLAN.md`.

## Unresolved decisions and assumptions
See `docs/project-management/DECISIONS.md` (sections "Open" and "Assumptions").
