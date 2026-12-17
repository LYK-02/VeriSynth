---
name: skill-orchestrator
description: Task-to-skill routing orchestrator mapping every VeriSynth workstream and all installed .agents/skills/ skills to concrete engineering tasks automatically. Use at task kickoff or when planning multi-domain work across frontend, backend, LLM pipeline, security, testing, and release tasks.
---

# VeriSynth Skill Orchestrator

Matches every engineering task in VeriSynth (`TASK_TRACKER.md` + ad-hoc requests) to the exact skills installed under `.agents/skills/` so specialized standards run automatically instead of relying on memory.

## Precedence Contract
1. `AGENTS.md`, `docs/design/DESIGN_SYSTEM.md`, and `docs/project-management/DECISIONS.md` always win over generic skill guidance (`D-001` no LangChain, `D-002` SQLite only, `D-009` light mode only, `D-010` SWR, free/open-weight models only).
2. Read the selected `SKILL.md` files before mutating files in that domain.
3. Combine verification hierarchies: `gravitas` executable proof + `test-automator` test coverage + `code-review-excellence` diff inspection + `unslop` visual screenshot check for UI work.

---

## Remaining VeriSynth Task Routing (`TASK_TRACKER.md`)

| Task ID | Owner | Core Docs to Read | Auto-Loaded `.agents/skills/` |
|---|---|---|---|
| **T-023** Review Gate UI (S4) | B | `UI_UX_SPECIFICATION.md` (S4), `DESIGN_SYSTEM.md`, `STATE_MANAGEMENT.md`, `API_SPECIFICATION.md`, `EDGE_CASES.md` (E12, E16–E19, E27) | `gravitas`, `frontend-developer`, `frontend-security-coder`, `unslop` (Polish mode), `error-handling-patterns`, `test-automator`, `code-review-excellence` |
| **T-024** Brief Generation + Re-verify + Templates | A | `BACKEND_PIPELINE.md`, `PROMPT_CONTRACTS.md`, `HALLUCINATION_MITIGATION.md`, `LLM_PROVIDERS.md`, `API_SPECIFICATION.md`, `EDGE_CASES.md` | `gravitas`, `ai-engineer`, `prompt-engineering-patterns`, `llm-evaluation`, `error-handling-patterns`, `backend-architect`, `test-automator`, `code-review-excellence` |
| **T-025** S5 Brief + S6 Audit UI | B | `UI_UX_SPECIFICATION.md` (S5, S6), `DESIGN_SYSTEM.md`, `API_SPECIFICATION.md` | `gravitas`, `frontend-developer`, `frontend-security-coder`, `unslop` (Polish mode), `test-automator`, `code-review-excellence` |
| **T-026** Deploy Skeleton to Free Hosts | A | `DEPLOYMENT_PLAN.md`, `ENVIRONMENT.md`, `OBSERVABILITY.md`, `SECURITY_PRIVACY.md` | `gravitas`, `backend-security-coder`, `secrets-management`, `security-auditor`, `security-scanning-security-dependencies`, `security-scanning-security-hardening`, `threat-modeling-expert`, `debugger` |
| **T-030** Stopwatch Trial (12 interviews, 2 timers) | A+B | `ACCEPTANCE_CRITERIA.md`, `EVALUATION_PLAN.md`, `PRD.md` | `gravitas`, `llm-evaluation`, `test-automator` |
| **T-031** Audio Path (should-have) | A | `AUDIO_TRANSCRIPTION_SPEC.md`, `BACKEND_PIPELINE.md`, `VALIDATION_RULES.md`, `ERROR_HANDLING.md` | `gravitas`, `backend-architect`, `api-design-principles`, `error-handling-patterns`, `backend-security-coder`, `ml-engineer`, `find-docs`, `test-automator` |
| **T-032** Landing Page S1 | B | `UI_UX_SPECIFICATION.md` (S1), `DESIGN_SYSTEM.md`, `PRD.md` | `gravitas`, `frontend-developer`, `frontend-security-coder`, `unslop` (hero visual + Polish mode within `DESIGN_SYSTEM.md`), `test-automator`, `code-review-excellence` |
| **T-033** Architecture, AI Disclosure & Responsible AI Docs | B | `SYSTEM_ARCHITECTURE.md`, `RESPONSIBLE_AI.md`, `OBSERVABILITY.md`, `DEMO_GUIDE.md` | `gravitas`, `architecture-patterns`, `threat-modeling-expert`, `llm-evaluation`, `code-review-excellence` |
| **T-001 / T-003 / T-034 / T-035** Console limits, Devpost, Demo | A+B | `DECISIONS.md` (`D-007`), `LLM_PROVIDERS.md`, `DEMO_GUIDE.md`, `ACCEPTANCE_CRITERIA.md` | `gravitas`, `security-auditor`, `llm-evaluation`, `devpost-demo-video` |

---

## Full `.agents/skills/` Catalog Map (33 Installed Skills)

| Skill | Category | When Loaded Automatically |
|---|---|---|
| `gravitas` | Core reliability | **Every task** (invariants, Policy/Decision records, verification hierarchy) |
| `code-review-excellence` | Review | **Every non-trivial change** before committing or finishing |
| `test-automator` | QA & testing | Whenever adding tests (`pytest`, Playwright, Axe) or verifying regressions |
| `debugger` | Diagnostics | Any test failure, runtime bug, build error, or flaky behavior |
| `frontend-developer` | Frontend | Any Next.js 15 / React 19 / Tailwind / SWR component or page task |
| `frontend-security-coder` | Frontend security | XSS prevention, token storage, URL encoding, CSP, external links |
| `unslop` | UI craft | Visual/screenshot audit and Polish-mode refinements inside `DESIGN_SYSTEM.md` |
| `backend-architect` | Backend | FastAPI service design, lifecycle, background worker, scalability |
| `api-design-principles` | API contract | HTTP endpoints, status codes, idempotency, pagination, envelopes |
| `architecture-patterns` | Architecture | Layer boundaries (`db/`, `security/`, `llm/`, `pipeline/`, `api/`) |
| `error-handling-patterns` | Resilience | Retry/failover, `ErrorCode` mapping, explicit failure states |
| `backend-security-coder` | Backend security | Input validation, multipart safety, path/SQL parameterization, headers |
| `auth-implementation-patterns` | Tokens & access | Run capability tokens, HMAC/SHA-256 verification, rate limits |
| `secrets-management` | Secrets & env | `.env` hygiene, key redaction, deployment environment config |
| `sast-configuration` | Static security | Configuring or tightening `ruff` security rules / static checks |
| `security-auditor` | Security review | Cross-layer security, privacy boundary, and compliance audits |
| `security-scanning-security-dependencies` | Supply chain | Auditing `requirements.txt` / `package-lock.json` vulnerabilities |
| `security-scanning-security-hardening` | Defense-in-depth | Multi-layer hardening across backend, frontend, and deploy config |
| `threat-modeling-expert` | Threat modeling | STRIDE review of PII scrubbing, LLM boundary, or deploy topology |
| `ai-engineer` | LLM engineering | Multi-provider LLM router, schema validation, structured outputs |
| `prompt-engineering-patterns` | Prompt craft | Editing `src/backend/llm/prompts/*.md` for extraction/cluster/brief |
| `llm-evaluation` | AI evaluation | Measuring precision/recall/hallucinations against `expected_counts.json` |
| `ml-engineer` | ML / Audio | Audio transcription model integration (`T-031`) or inference limits |
| `devpost-demo-video` | Hackathon demo | Generating 1080p screen-recorded demo video, TTS voiceover & captions (`T-034`) |
| `code-refactoring-refactor-clean` | Refactoring | Cleaning complex modules or splitting helpers safely |
| `find-docs` | Documentation lookup | Verifying current SDK/framework APIs (Next.js, SWR, FastAPI, Whisper) |
| `context7-cli` | Documentation lookup | Using `ctx7` CLI when user invokes Context7 workflows |
| `context7-mcp` | Documentation lookup | Using Context7 MCP library docs when enabled |
| `git-advanced-workflows` | Git workflows | Complex branching, rebasing, worktrees, or history recovery |
| `langchain-architecture` | Architectural hold | **Standby** — skipped per `D-001` (direct Python async pipeline) unless reversed |
| `rag-implementation` | Architectural hold | **Standby** — VeriSynth uses whole-transcript/chunked SQL verification (`D-002`) |
| `embedding-strategies` | Architectural hold | **Standby** — only active if semantic vector retrieval is added via `DECISIONS.md` |
| `vector-database-engineer` | Architectural hold | **Standby** — only active if vector DB is approved beyond SQLite (`D-002`) |
