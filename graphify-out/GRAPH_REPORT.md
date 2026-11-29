# Graph Report - VeriSynth  (2026-11-30)

## Corpus Check
- Corpus is ~24,502 words - fits in a single context window. You may not need a graph.

## Summary
- 527 nodes · 861 edges · 42 communities (24 shown, 18 thin omitted)
- Extraction: 84% EXTRACTED · 15% INFERRED · 1% AMBIGUOUS · INFERRED: 133 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- SQLite Repositories and Counting Tests
- Agent Prompts and Task Order
- Claim Extraction and Verification
- Free Providers and Recovery
- Demo Guide and Devpost Assets
- App Routes and Screen Specs
- Observability, Budgets and Operations
- SQLite Connection and Transactions
- Core Product and Technical Rules
- Agent Rules and Repo Governance
- Review Gate, Brief and Audit
- Decisions, Metrics and Constraints
- Backend Stack and Dependencies
- Schema, Retrieval and Validation
- MVP Scope and Cut Order
- Run Setup and Ingest Pipeline
- Frontend Architecture and Design Tokens
- PRD Goals and User Personas
- System Architecture and Data Flow
- State Management and UI Components
- Run Tokens and Usage Telemetry
- Provider Failover and Mock Tests
- Hackathon Eligibility and Submission
- Prompt Injection and Unit Testing
- Release Go/No-Go Gate
- Standard Error Envelope and Banner
- Exact Quote Verification Tradeoffs
- Anonymous Link-Token Access
- Pre-Commit Check Script
- Judging Window Operations
- Frontend Bundle Budget
- Speaker Identity Edge Cases
- LLM Grouping and Stance Limits
- English-Only Transcript Limit
- Free Host Cold-Start Limits
- CORS and Transport Security
- Security Headers and CSP
- Malicious Upload Safeguards
- XSS and SQLi Controls
- Package Metadata

## God Nodes (most connected - your core abstractions)
1. `DECISIONS.md (Architecture & Project Decisions)` - 18 edges
2. `Sequential Agent Prompt Execution Order` - 18 edges
3. `docs/README.md (48-File Documentation Index)` - 16 edges
4. `test_cascade_delete_and_ttl_purge()` - 13 edges
5. `AGENTS.md (Rules for AI Coding Agents)` - 13 edges
6. `Public URL Release Gate (A1-A16)` - 13 edges
7. `requirements.txt (Pinned Backend Dependencies)` - 12 edges
8. `Pure-Function Exact Substring Quote Verification` - 11 edges
9. `Devpost Submission Package & Checklist` - 11 edges
10. `_seed_run_with_interviews()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `README.md (Root Placeholder)` --semantically_similar_to--> `docs/README.md (48-File Documentation Index)`  [AMBIGUOUS] [semantically similar]
  README.md → docs/README.md
- `docs/README.md (48-File Documentation Index)` --conceptually_related_to--> `T-010 SQLite Persistence & Code-Only Counting Implementation`  [AMBIGUOUS]
  docs/README.md → MEMORY.md
- `Optimistic Locking (expected_version / 409 VERSION_CONFLICT)` --shares_data_with--> `T-010 SQLite Persistence & Code-Only Counting Implementation`  [INFERRED]
  docs/project-management/UPDATE_WORKFLOW.md → MEMORY.md
- `T-010 SQLite Persistence & Code-Only Counting Implementation` --implements--> `Polite Hypothetical Non-Support Rule`  [EXTRACTED]
  MEMORY.md → docs/planning/PRD.md
- `T-003: Confirm Teammate Eligibility & Devpost Team` --conceptually_related_to--> `HETIC AI Agents for Founders Challenge 2026`  [INFERRED]
  TASK_TRACKER.md → docs/README.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **VeriSynth Core Verification, Gate & Privacy Invariants** — agents_non_negotiable_rules, docs_planning_prd_code_counting_rule, docs_planning_prd_review_gate, docs_planning_prd_polite_hypothetical_rule, docs_planning_prd_weak_signal_rule, docs_planning_trd_deterministic_quote_verification, docs_planning_trd_local_pii_scrub [EXTRACTED 1.00]
- **Founder Review Gate Mutation, Lock & Concurrency Protocol** — docs_planning_prd_review_gate, docs_planning_app_flow_s4_review_gate, docs_project_management_update_workflow_theme_mutations, docs_project_management_update_workflow_lock_review, docs_project_management_update_workflow_optimistic_concurrency, docs_project_management_update_workflow_idempotency_key [EXTRACTED 1.00]
- **Free-Tier Provider Failover & Rate-Limit Governance** — docs_readme_provider_failover_chain, docs_project_management_decisions_d004, docs_project_management_decisions_d007, docs_planning_trd_groq_rate_limit_budget, docs_planning_trd_token_disclosure_telemetry [EXTRACTED 1.00]
- **VeriSynth Screen Navigation & Route Guard Architecture (S1-S7)** — docs_planning_app_flow_s1_landing, docs_planning_app_flow_s2_new_run, docs_planning_app_flow_s3_processing, docs_planning_app_flow_s4_review_gate, docs_planning_app_flow_s5_final_brief, docs_planning_app_flow_s6_audit_log, docs_planning_app_flow_s7_expired, docs_planning_app_flow_route_guards [EXTRACTED 1.00]
- **Pinned Python Backend & Test Tooling Stack** — requirements_fastapi, requirements_uvicorn, requirements_pydantic, requirements_httpx, requirements_python_multipart, requirements_pytest, requirements_pytest_asyncio, requirements_respx, requirements_ruff, requirements_black [EXTRACTED 1.00]
- **Agent Pre-Task Grounding, Task Tracking & Memory Loop** — agents_rules_gravitas_gravitas_workflow, agents_doc_first_rule, agents_engineering_rules, memory_doc, changelog_doc, task_tracker_doc [EXTRACTED 1.00]
- **Deterministic Quote Verification Subsystem** — docs_architecture_database_schema_turns, docs_architecture_database_schema_claims, docs_architecture_data_flow_verify_stage, docs_design_feature_why_what_how_f6_deterministic_verification, docs_design_validation_rules_verification_rules, docs_architecture_project_structure_backend_layout [EXTRACTED 1.00]
- **Founder Review Gate & Audit Trail** — docs_architecture_api_specification_review_endpoints, docs_architecture_api_specification_idempotency, docs_architecture_database_schema_themes, docs_architecture_database_schema_theme_claims, docs_architecture_database_schema_decisions, docs_architecture_data_flow_review_gate_stage, docs_design_feature_why_what_how_f8_founder_review_gate, docs_design_ui_ux_specification_s4_review_gate [EXTRACTED 1.00]
- **Deterministic Hypothesis Audit Scoring** — docs_architecture_database_schema_hypotheses, docs_architecture_database_schema_claims, docs_architecture_data_flow_recount_stage, docs_design_feature_why_what_how_f9_hypothesis_audit, docs_design_validation_rules_hypothesis_verdict_rules, docs_design_ui_ux_specification_s4_review_gate [EXTRACTED 1.00]
- **Local PII Scrub & Privacy Boundary** — docs_architecture_database_schema_interviews, docs_architecture_data_flow_scrub_stage, docs_design_feature_why_what_how_f3_pii_scrub, docs_memory_memory_privacy_controls, docs_memory_memory_retrieval_llm_context_assembly, docs_architecture_system_architecture_boundaries [EXTRACTED 1.00]
- **Multi-Provider Free-Tier LLM Failover Chain** — docs_architecture_integration_spec_provider_router, docs_architecture_integration_spec_gemini_provider, docs_architecture_integration_spec_groq_provider, docs_architecture_integration_spec_openrouter_ollama, docs_architecture_database_schema_llm_usage, docs_design_feature_why_what_how_f13_provider_failover [EXTRACTED 1.00]
- **Paper Trail UI Design System** — docs_design_design_system_color_tokens, docs_design_design_system_typography_layout, docs_design_design_system_components, docs_design_design_system_a11y_motion, docs_design_ui_ux_specification_s4_review_gate, docs_architecture_project_structure_frontend_layout [EXTRACTED 1.00]
- **Run-Scoped State & TTL Memory Lifecycle** — docs_architecture_database_schema_runs, docs_architecture_system_architecture_state_machine, docs_memory_memory_system_run_scoped_memory, docs_memory_memory_update_mutation_lifecycle, docs_memory_memory_update_write_rules, docs_design_ui_ux_specification_s7_expired [INFERRED 0.95]
- **Approved Python Backend Dependencies** — docs_development_dependencies_fastapi, docs_development_dependencies_pydantic, docs_development_dependencies_httpx, docs_development_dependencies_python_multipart, docs_development_dependencies_python_test_and_lint_packages, docs_development_dependencies_sqlite3_no_orm [EXTRACTED 1.00]
- **Agent Prompt Execution Order (T-001 through REVIEW)** — docs_development_agent_prompts_t_001_verify_free_models_doc, docs_development_agent_prompts_t_010_database_and_repositories_doc, docs_development_agent_prompts_t_011_012_ingest_and_scrub_doc, docs_development_agent_prompts_t_013_provider_router_doc, docs_development_agent_prompts_t_016_benchmark_fixtures_doc, docs_development_agent_prompts_t_014_extract_stage_doc, docs_development_agent_prompts_t_015_verify_stage_doc, docs_development_agent_prompts_t_020_cluster_and_hypothesis_audit_doc, docs_development_agent_prompts_t_021_review_apis_doc, docs_development_agent_prompts_t_017_022_frontend_foundation_new_run_processing_doc, docs_development_agent_prompts_t_023_review_gate_ui_doc, docs_development_agent_prompts_t_024_025_brief_and_audit_doc, docs_development_agent_prompts_t_026_deployment_doc, docs_development_agent_prompts_t_030_time_saved_trial_support_doc, docs_development_agent_prompts_t_033_devpost_assets_doc, docs_development_agent_prompts_review_security_and_acceptance_audit_doc [EXTRACTED 1.00]
- **Anti-Hallucination Counting, Verification, and Review Gate Guardrails** — docs_development_agent_prompts_t_010_database_and_repositories_counting_and_verdicts, docs_development_agent_prompts_t_014_extract_stage_prompt_hardened_extraction, docs_development_agent_prompts_t_015_verify_stage_deterministic_verification, docs_development_agent_prompts_t_020_cluster_and_hypothesis_audit_clustering_and_recount, docs_development_agent_prompts_t_021_review_apis_review_gate_endpoints, docs_development_agent_prompts_t_023_review_gate_ui_s4_workspace_and_actions, docs_development_agent_prompts_t_024_025_brief_and_audit_reverified_brief_pipeline [INFERRED 0.95]
- **Free-Tier Environment and Provider Router Failover** — docs_development_dependencies_forbidden_packages, docs_development_environment_provider_credentials, docs_development_environment_model_env_variables, docs_development_agent_prompts_t_001_verify_free_models_console_verification, docs_development_agent_prompts_t_013_provider_router_failover_chain, docs_development_agent_prompts_t_013_provider_router_cooldown_repair_and_mock [INFERRED 0.95]
- **PII Scrubbing, No-Log Policy, Secret Hygiene, and TTL Purge** — docs_development_environment_startup_and_secret_rules, docs_development_agent_prompts_t_011_012_ingest_and_scrub_pii_scrubbing, docs_development_agent_prompts_t_013_provider_router_failover_chain, docs_development_agent_prompts_t_026_deployment_docker_purge_and_secret_scan, docs_development_agent_prompts_review_security_and_acceptance_audit_adversarial_probes [INFERRED 0.95]
- **Synthetic Benchmark Ground Truth Validation Loop** — docs_development_agent_prompts_t_016_benchmark_fixtures_synthetic_interviews, docs_development_agent_prompts_t_016_benchmark_fixtures_expected_counts_and_validator, docs_development_agent_prompts_t_014_extract_stage_prompt_hardened_extraction, docs_development_agent_prompts_t_015_verify_stage_deterministic_verification, docs_development_agent_prompts_t_020_cluster_and_hypothesis_audit_clustering_and_recount [INFERRED 0.95]
- **Evidence Verification and Human Review Gate** — docs_delivery_demo_guide_human_judgment_principle, docs_quality_acceptance_criteria_a2_verified_quotes_only, docs_quality_acceptance_criteria_a3_sql_unique_counts, docs_quality_acceptance_criteria_a6_review_gate_lock, docs_quality_error_handling_fail_safely_principle, docs_quality_known_issues_k12_verbosity_bias, docs_quality_security_prompt_injection_defense, docs_quality_testing_strategy_expected_counts_ground_truth [INFERRED 0.95]
- **Free-Tier Resilience, Failover, and Recovery Pipeline** — docs_delivery_demo_guide_google_ai_studio, docs_delivery_demo_guide_groq, docs_delivery_demo_guide_openrouter_free, docs_delivery_demo_guide_ollama_local, docs_quality_edge_cases_resilience_failover_cases, docs_quality_error_handling_pipeline_stage_recovery, docs_operations_performance_budget_free_tier_limits, docs_operations_production_readiness_reliability_gate, docs_quality_acceptance_criteria_a9_provider_failover [INFERRED 0.85]
- **Ephemeral 24h Privacy and Token Security Model** — docs_operations_backup_recovery_ephemeral_24h_ttl, docs_quality_security_runtoken, docs_quality_security_ttl_and_scrub_verification, docs_operations_observability_structured_json_logging, docs_quality_known_issues_k1_pii_scrub_limits, docs_quality_known_issues_k11_no_accounts_token_access, docs_quality_acceptance_criteria_a11_delete_run [INFERRED 0.95]

## Communities (42 total, 18 thin omitted)

### Community 0 - "SQLite Repositories and Counting Tests"
Cohesion: 0.05
Nodes (40): add_interview(), add_llm_usage(), add_run_event(), add_turns(), append_decision(), audit_hypotheses(), check_expected_version(), compute_hypothesis_verdict() (+32 more)

### Community 1 - "Agent Prompts and Task Order"
Cohesion: 0.06
Nodes (72): Agent Prompts Guide (00_START_HERE), Sequential Agent Prompt Execution Order, Universal Session Starter, End-of-Task Verification, and Human Review, 8 Adversarial Security, Gate, and Grounding Audit Probes, Final Security and Acceptance Audit Prompt (REVIEW), Human Console Verification of Free-Tier Models and Quotas (D-007), T-001 Verify Free Models and Limits Prompt, Repository-Only Participant Counting and Pure Hypothesis Verdict Function (+64 more)

### Community 2 - "Claim Extraction and Verification"
Cohesion: 0.06
Nodes (43): Review Payload Shape, Stage 6: Cluster Themes, Stage 4: Extract Claims, Stage 1: Ingest, Stage 2: Local Scrub, Stage 3: Transcribe (Audio Only), Stage 5: Deterministic Verify, claims Table (+35 more)

### Community 3 - "Free Providers and Recovery"
Cohesion: 0.06
Nodes (36): AI Disclosure Statement, Google AI Studio (Free Tier Primary LLM), Groq (Free Tier Fallback LLM & Optional Whisper), Ollama (Local Open-Weight Offline Fallback), OpenRouter (:free Fallback LLM), Recovery Scenarios Playbook, Dec 15 Scratch Redeploy Drill, Free-Tier Docker Backend Host (HF Space or Render) (+28 more)

### Community 4 - "Demo Guide and Devpost Assets"
Cohesion: 0.08
Nodes (36): Demo Guide and Devpost Submission, Demo Video Script (2:45), Devpost Submission Package & Checklist, HETIC AI Agents for Founders Challenge 2026, Human Judgment Principle, README.md Reference, Responsible AI Section, SYSTEM_ARCHITECTURE.md Reference (+28 more)

### Community 5 - "App Routes and Screen Specs"
Cohesion: 0.10
Nodes (29): APP_FLOW.md (Routes, Guards & Global Navigation), Token & State Route Guards (X-Run-Token), S1 Landing Screen (/), S2 New Run Screen (/new), S3 Processing Screen (/runs/{id}/processing), S4 Review Gate Screen (/runs/{id}/review), S5 Final Brief Screen (/runs/{id}/brief), S6 Audit Log Screen (/runs/{id}/audit) (+21 more)

### Community 6 - "Observability, Budgets and Operations"
Cohesion: 0.08
Nodes (25): Non-User Asset Backups, Ephemeral 24h TTL Data Philosophy, Deployment Rollback Procedure, 4-Step Run Debug Procedure, run_events Diagnostic Log, Structured JSON Stdout Logging, Pipeline & UI Latency Targets, Quality Readiness Gate (+17 more)

### Community 7 - "SQLite Connection and Transactions"
Cohesion: 0.15
Nodes (4): get_connection(), init_db(), transaction(), db_conn()

### Community 8 - "Core Product and Technical Rules"
Cohesion: 0.13
Nodes (16): Non-Negotiable Product Rules, Code-Only Counting & Verified-Quote Rule, T4 Deterministic Substring Quote Verification & Scrubbed Offsets, TRD.md (Technical Requirements Document), Groq Rate-Limit & Latency Budget (<=2500 tok/chunk, <8000 TPM, <=4 min), T5 Local Pre-Network PII Scrubbing, T7/T9 Resumable Stage Persistence & 24h RUN_TTL_HOURS, T2 Strict LLM JSON Validation & <=2 Chunk Retries (+8 more)

### Community 9 - "Agent Rules and Repo Governance"
Cohesion: 0.26
Nodes (15): AGENTS.md (Rules for AI Coding Agents), Documentation-First Source of Truth Rule, Agent Engineering, Vertical-Slice & Granular Git Rules, gravitas.md (Always-On Pre-Task Agent Rule), Gravitas Pre-Task Grounding & Verification Workflow, CHANGELOG.md (Project Change History), D-007 (Open): Console-Verified Free Model IDs & Limits, docs/README.md (48-File Documentation Index) (+7 more)

### Community 10 - "Review Gate, Brief and Audit"
Cohesion: 0.18
Nodes (15): Review, Lock, Brief & Audit Endpoints, Stages 9-10: Brief & Export, Stage 7: SQL Recount, Stage 8: Founder Review Gate, briefs Table, decisions Table (Append-Only Audit Log), F8-F11 Review Gate, Audit & Brief Specs, F10: Decision Brief & Export (+7 more)

### Community 11 - "Decisions, Metrics and Constraints"
Cohesion: 0.14
Nodes (15): 12-Interview Benchmark Success Metric (>=70% Measured Time Reduction), Concurrency Cap (3) & Free-Quota Assumptions, D-005 (Open): Free Backend Host Selection (HF Space vs Render), D-009: Light Theme Only ('Paper Trail'), D-010 (Open): SWR vs React Query, D-012: Synthetic Data Only for Public Demo, D-013 (Open): Optional Ollama Offline Fallback, DECISIONS.md (Architecture & Project Decisions) (+7 more)

### Community 12 - "Backend Stack and Dependencies"
Cohesion: 0.19
Nodes (13): D-002: FastAPI + Next.js + SQLite Stack, Optimistic Locking (expected_version / 409 VERSION_CONFLICT), T-010 SQLite Persistence & Code-Only Counting Implementation, black==26.10.1, requirements.txt (Pinned Backend Dependencies), fastapi==0.165.0, httpx==0.29.0, pydantic==2.14.4 (+5 more)

### Community 13 - "Schema, Retrieval and Validation"
Cohesion: 0.24
Nodes (12): API Specification (REST, JSON), Database Schema (SQLite), SQLite & Excluded Persistence Infrastructure, Feature Specifications, Feature Why / What / How, Validation Rules, Memory Retrieval, Indexed SQL Read Paths (+4 more)

### Community 14 - "MVP Scope and Cut Order"
Cohesion: 0.20
Nodes (12): Founder Review Gate (F8), Weak-Signal Badge Rule (<30% Interviewees), SCOPE.md (MVP, Should-Have & Cut Order), MVP Deliverable Scope (Dec 15 Target), Non-Cuttable Core & Priority Cut Order, Run Scale & Budget Boundaries (<=25 Interviews, <=60 Audio Min, $0), Should-Have Scope (Audio, Follow-Up Questions, CSV Export), D-006 (Open): Conditional Audio Support Gate (+4 more)

### Community 15 - "Run Setup and Ingest Pipeline"
Cohesion: 0.25
Nodes (11): App-Level Rate Limits, Run Lifecycle & Demo Endpoints, hypotheses Table, Correctness Scope & Concurrency Cap, F1-F4 Setup, Ingestion, Scrub & Transcription Specs, F1: Run Setup with Hypotheses, F2: Interview Ingestion, F3: Local PII Scrub (+3 more)

### Community 16 - "Frontend Architecture and Design Tokens"
Cohesion: 0.18
Nodes (11): Frontend Layout (src/frontend/), Key & Browser Security Boundaries, Run State Machine, Next.js (App Router) + TypeScript + Tailwind, Plain Python Stage Functions, Paper Trail Color Tokens (tokens.css), Design System — Paper Trail, Typography, Spacing & Radius Scale (+3 more)

### Community 17 - "PRD Goals and User Personas"
Cohesion: 0.24
Nodes (10): Team-Priced Discovery Tools (Dovetail, Condens, Looppanel), PRD.md (Product Requirements Document), Quote-Verified Evidence Matrix & Hypothesis Audit (F9), HETIC Judging Criteria Mapping (Time Saved, Human Judgment, Agent Design, Frugality, UX, Responsible AI), PRD Non-Goals (No Bots, CRM, Accounts, Sentiment, Paid APIs), Anti-Persona: Enterprise Research Teams, USER_PERSONAS.md (Personas & Anti-Persona), Persona P1: Aisha (Solo Pre-Seed Founder) (+2 more)

### Community 18 - "System Architecture and Data Flow"
Cohesion: 0.29
Nodes (7): Data Flow Specification, Data Flow Invariants, Integration Spec — Model Providers, Project Structure, System Architecture, Five Architecture Principles, Tech Stack

### Community 19 - "State Management and UI Components"
Cohesion: 0.33
Nodes (6): Idempotency & Optimistic Locking, Accessibility, Motion & Editorial Voice, Paper Trail UI Components, Polling Cadence, Optimistic Concurrency & ErrorBanner, Screen S3: Processing (/runs/{id}/processing), Versioning & Content-Hash Duplicate Handling

### Community 20 - "Run Tokens and Usage Telemetry"
Cohesion: 0.40
Nodes (6): X-Run-Token Authentication, llm_usage Table, run_events Table, runs Table, LLM Usage Logging Contract, Constant-Time Run Token Access Control

### Community 21 - "Provider Failover and Mock Tests"
Cohesion: 0.50
Nodes (4): D-004: Free-Only Providers & Failover Order, Provider Failover Chain (Gemini -> Groq -> OpenRouter :free -> Ollama), respx==0.23.1, T-013: Provider Router & Mocked-429 Test

### Community 22 - "Hackathon Eligibility and Submission"
Cohesion: 0.50
Nodes (4): HETIC AI Agents for Founders Challenge 2026, VeriSynth Product Concept, T-003: Confirm Teammate Eligibility & Devpost Team, T-035: Devpost Submission & Fresh-Browser Public Link Check

### Community 23 - "Prompt Injection and Unit Testing"
Cohesion: 0.67
Nodes (3): LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28), Transcript Prompt Injection Defense, Backend Unit Tests (pytest & respx)

## Ambiguous Edges - Review These
- `T-010 SQLite Persistence & Code-Only Counting Implementation` → `docs/README.md (48-File Documentation Index)`  [AMBIGUOUS]
  docs/README.md · relation: conceptually_related_to
- `README.md (Root Placeholder)` → `docs/README.md (48-File Documentation Index)`  [AMBIGUOUS]
  README.md · relation: semantically_similar_to
- `Frontend Layout (src/frontend/)` → `Client State, Optimistic Overlay & Undo Buffer`  [AMBIGUOUS]
  docs/design/STATE_MANAGEMENT.md · relation: implements
- `Custom VTT Parser and Rate Limiter Preference` → `Transcript Ingest, Deduplication, and Speaker Label Parsing`  [AMBIGUOUS]
  docs/development/agent-prompts/T-011-012_ingest_and_scrub.md · relation: conceptually_related_to
- `Custom VTT Parser and Rate Limiter Preference` → `Constant-Time Run Token Auth, Optimistic Locking, Idempotency, and Transactional Decisions`  [AMBIGUOUS]
  docs/development/agent-prompts/T-021_review_apis.md · relation: conceptually_related_to
- `Approved Frontend Packages (Next.js, React, Tailwind, Playwright)` → `Next.js App Router Foundation, Design Tokens, and UI Primitives`  [AMBIGUOUS]
  docs/development/DEPENDENCIES.md · relation: conceptually_related_to
- `Ollama (Local Open-Weight Offline Fallback)` → `Live-Provider Smoke Script (Dec 1, 12, 16)`  [AMBIGUOUS]
  docs/quality/TESTING_STRATEGY.md · relation: conceptually_related_to
- `Free-Tier Docker Backend Host (HF Space or Render)` → `Keep-Alive & Judging Window (Dec 18 - Jan 8, 2027)`  [AMBIGUOUS]
  docs/operations/DEPLOYMENT.md · relation: conceptually_related_to

## Knowledge Gaps
- **112 isolated node(s):** `verisynth`, `Documentation-First Source of Truth Rule`, `Agent Engineering, Vertical-Slice & Granular Git Rules`, `Workspace Skills Consolidation (.agents/skills/)`, `T-011: Ingest, Speaker Parsing & too_short Rule` (+107 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 160 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `docs/README.md (48-File Documentation Index)` connect `Agent Rules and Repo Governance` to `App Routes and Screen Specs`, `Core Product and Technical Rules`, `Decisions, Metrics and Constraints`, `Backend Stack and Dependencies`, `MVP Scope and Cut Order`, `PRD Goals and User Personas`, `Hackathon Eligibility and Submission`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **What connects `verisynth`, `Documentation-First Source of Truth Rule`, `Agent Engineering, Vertical-Slice & Granular Git Rules` to the rest of the system?**
  _112 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `SQLite Repositories and Counting Tests` be split into smaller, more focused modules?**
  _Cohesion score 0.05389876880984952 - nodes in this community are weakly interconnected._
- **Why does `Devpost Submission Package & Checklist` connect `Demo Guide and Devpost Assets` to `Free Providers and Recovery`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._
- **Should `Agent Prompts and Task Order` be split into smaller, more focused modules?**
  _Cohesion score 0.05516431924882629 - nodes in this community are weakly interconnected._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `T-010 SQLite Persistence & Code-Only Counting Implementation` and `docs/README.md (48-File Documentation Index)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `README.md (Root Placeholder)` and `docs/README.md (48-File Documentation Index)`?**
  _Edge tagged AMBIGUOUS (relation: semantically_similar_to) - confidence is low._