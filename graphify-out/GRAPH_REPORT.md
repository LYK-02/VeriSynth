# Graph Report - VeriSynth  (2026-12-01)

## Corpus Check
- 174 files · ~90,538 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 3, .example 1)

## Summary
- 1702 nodes · 4098 edges · 114 communities (82 shown, 32 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 242 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1dc27806`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- run_extract_stage
- Sequential Agent Prompt Execution Order
- Provider Router (src/backend/llm/router.py)
- AI Disclosure Statement
- Edge Cases Catalog (E1-E32)
- USER_FLOWS.md (End-to-End User Journeys)
- Public URL Release Gate (A1-A16)
- main.py
- TRD.md (Technical Requirements Document)
- AGENTS.md (Rules for AI Coding Agents)
- Review, Lock, Brief & Audit Endpoints
- DECISIONS.md (Architecture & Project Decisions)
- UPDATE_WORKFLOW.md (State Mutations, Undo & Concurrency)
- API Specification (REST, JSON)
- VeriSynth Multi-Stage Synthesis Pipeline
- Run Lifecycle & Demo Endpoints
- Frontend Layout (src/frontend/)
- docs/README.md (48-File Documentation Index)
- Data Flow Specification
- test_router.py
- GroqTokenBucket
- ingest.py
- HETIC AI Agents for Founders Challenge 2026
- LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28)
- DECISIONS.md Reference
- ErrorBanner UI Error Handling
- Fail Visibly and Safely Principle
- K11 No-Accounts Link+Token Access Caveat
- check.sh
- Judging Window Metrics
- Frontend Bundle & Font Budget
- Speaker & Participant Identity Cases (E6-E7)
- K3-K4 LLM Theme Grouping & Stance Suggestion Errors
- K5 English-Only Transcript Limit
- K7-K8 Free-Tier Model Drift & Ephemeral Host Constraints
- CORS, CSRF & HTTPS Transport Controls
- Security HTTP Headers & CSP
- Malicious Upload Controls
- XSS & SQL Injection Controls
- verisynth
- chunking.py
- Failover, Restart Recovery & Fallback Cases (E13-E15, E23, E25, E30-E32)
- run_verify_stage
- Ephemeral 24h TTL Data Philosophy
- router.py
- Demo Guide and Devpost Submission
- /health Endpoint
- run_events Diagnostic Log
- logging.py
- get_connection
- router.py
- test_verify.py
- claims Table
- package.json
- verify.py
- scrub.py
- MockProvider
- OpenAICompatibleProvider
- runner.py
- cluster.py
- merge_themes
- Devpost Submission Package & Checklist
- SectionAllowlist
- Button
- F12: Benchmark Pack
- themes Table
- ExtractedClaimItem
- Observability Specification
- check_fixtures.py
- AppContainer
- Settings
- types.ts
- repositories.py
- audit/page.tsx
- ApiDomainError
- add_interview
- new/page.tsx
- pipeline/brief.py
- NvidiaProvider
- test_api.py
- @playwright/test
- get_run_status
- PipelineWorker
- BaseModel
- processing/page.tsx
- compilerOptions
- review/page.tsx
- OllamaProvider
- IdempotencyStore
- eslint.config.mjs
- layout.tsx
- BriefReportView.tsx
- get_brief
- Banner.tsx
- scripts
- dependencies
- Task Skill Orchestrator
- _assemble_evidence
- normalize_quote
- tailwindcss
- MEMORY.md
- Provider
- GeminiProvider

## God Nodes (most connected - your core abstractions)
1. `ProviderRouter` - 71 edges
2. `Settings` - 38 edges
3. `get_connection()` - 38 edges
4. `MockProvider` - 37 edges
5. `generate_and_save_brief()` - 37 edges
6. `ApiDomainError` - 32 edges
7. `run_pipeline()` - 29 edges
8. `create_app()` - 28 edges
9. `parse_turns()` - 28 edges
10. `transaction()` - 28 edges

## Surprising Connections (you probably didn't know these)
- `README.md (Root Placeholder)` --semantically_similar_to--> `docs/README.md (48-File Documentation Index)`  [AMBIGUOUS] [semantically similar]
  README.md → docs/README.md
- `Optimistic Locking (expected_version / 409 VERSION_CONFLICT)` --shares_data_with--> `T-010 SQLite Persistence & Code-Only Counting Implementation`  [INFERRED]
  docs/project-management/UPDATE_WORKFLOW.md → MEMORY.md
- `docs/README.md (48-File Documentation Index)` --conceptually_related_to--> `T-010 SQLite Persistence & Code-Only Counting Implementation`  [AMBIGUOUS]
  docs/README.md → MEMORY.md
- `test_schema_normalizes_string_null_and_think_wrappers()` --uses--> `ClusterThemesResponse`  [INFERRED]
  tests/backend/test_router.py → src/backend/llm/schemas.py
- `test_default_timeout_propagated_to_provider_complete()` --uses--> `MockProvider`  [INFERRED]
  tests/backend/test_router.py → src/backend/llm/base.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Agent Pre-Task Grounding, Task Tracking & Memory Loop** — agents_rules_gravitas_gravitas_workflow, agents_doc_first_rule, agents_engineering_rules, memory_doc, changelog_doc, task_tracker_doc [EXTRACTED 1.00]
- **Agent Prompt Execution Order (T-001 through REVIEW)** — docs_development_agent_prompts_t_001_verify_free_models_doc, docs_development_agent_prompts_t_010_database_and_repositories_doc, docs_development_agent_prompts_t_011_012_ingest_and_scrub_doc, docs_development_agent_prompts_t_013_provider_router_doc, docs_development_agent_prompts_t_016_benchmark_fixtures_doc, docs_development_agent_prompts_t_014_extract_stage_doc, docs_development_agent_prompts_t_015_verify_stage_doc, docs_development_agent_prompts_t_020_cluster_and_hypothesis_audit_doc, docs_development_agent_prompts_t_021_review_apis_doc, docs_development_agent_prompts_t_017_022_frontend_foundation_new_run_processing_doc, docs_development_agent_prompts_t_023_review_gate_ui_doc, docs_development_agent_prompts_t_024_025_brief_and_audit_doc, docs_development_agent_prompts_t_026_deployment_doc, docs_development_agent_prompts_t_030_time_saved_trial_support_doc, docs_development_agent_prompts_t_033_devpost_assets_doc, docs_development_agent_prompts_review_security_and_acceptance_audit_doc [EXTRACTED 1.00]
- **Approved Python Backend Dependencies** — docs_development_dependencies_fastapi, docs_development_dependencies_pydantic, docs_development_dependencies_httpx, docs_development_dependencies_python_multipart, docs_development_dependencies_python_test_and_lint_packages, docs_development_dependencies_sqlite3_no_orm [EXTRACTED 1.00]
- **Deterministic Quote Verification Subsystem** — docs_architecture_database_schema_turns, docs_architecture_database_schema_claims, docs_architecture_data_flow_verify_stage, docs_design_feature_why_what_how_f6_deterministic_verification, docs_design_validation_rules_verification_rules, docs_architecture_project_structure_backend_layout [EXTRACTED 1.00]
- **Founder Review Gate & Audit Trail** — docs_architecture_api_specification_review_endpoints, docs_architecture_api_specification_idempotency, docs_architecture_database_schema_themes, docs_architecture_database_schema_theme_claims, docs_architecture_database_schema_decisions, docs_architecture_data_flow_review_gate_stage, docs_design_feature_why_what_how_f8_founder_review_gate, docs_design_ui_ux_specification_s4_review_gate [EXTRACTED 1.00]
- **Free-Tier Provider Failover & Rate-Limit Governance** — docs_readme_provider_failover_chain, docs_project_management_decisions_d004, docs_project_management_decisions_d007, docs_planning_trd_groq_rate_limit_budget, docs_planning_trd_token_disclosure_telemetry [EXTRACTED 1.00]
- **Deterministic Hypothesis Audit Scoring** — docs_architecture_database_schema_hypotheses, docs_architecture_database_schema_claims, docs_architecture_data_flow_recount_stage, docs_design_feature_why_what_how_f9_hypothesis_audit, docs_design_validation_rules_hypothesis_verdict_rules, docs_design_ui_ux_specification_s4_review_gate [EXTRACTED 1.00]
- **Multi-Provider Free-Tier LLM Failover Chain** — docs_architecture_integration_spec_provider_router, docs_architecture_integration_spec_gemini_provider, docs_architecture_integration_spec_groq_provider, docs_architecture_integration_spec_openrouter_ollama, docs_architecture_database_schema_llm_usage, docs_design_feature_why_what_how_f13_provider_failover [EXTRACTED 1.00]
- **VeriSynth Screen Navigation & Route Guard Architecture (S1-S7)** — docs_planning_app_flow_s1_landing, docs_planning_app_flow_s2_new_run, docs_planning_app_flow_s3_processing, docs_planning_app_flow_s4_review_gate, docs_planning_app_flow_s5_final_brief, docs_planning_app_flow_s6_audit_log, docs_planning_app_flow_s7_expired, docs_planning_app_flow_route_guards [EXTRACTED 1.00]
- **Paper Trail UI Design System** — docs_design_design_system_color_tokens, docs_design_design_system_typography_layout, docs_design_design_system_components, docs_design_design_system_a11y_motion, docs_design_ui_ux_specification_s4_review_gate, docs_architecture_project_structure_frontend_layout [EXTRACTED 1.00]
- **Pinned Python Backend & Test Tooling Stack** — requirements_fastapi, requirements_uvicorn, requirements_pydantic, requirements_httpx, requirements_python_multipart, requirements_pytest, requirements_pytest_asyncio, requirements_respx, requirements_ruff, requirements_black [EXTRACTED 1.00]
- **Local PII Scrub & Privacy Boundary** — docs_architecture_database_schema_interviews, docs_architecture_data_flow_scrub_stage, docs_design_feature_why_what_how_f3_pii_scrub, docs_memory_memory_privacy_controls, docs_memory_memory_retrieval_llm_context_assembly, docs_architecture_system_architecture_boundaries [EXTRACTED 1.00]
- **Founder Review Gate Mutation, Lock & Concurrency Protocol** — docs_planning_prd_review_gate, docs_planning_app_flow_s4_review_gate, docs_project_management_update_workflow_theme_mutations, docs_project_management_update_workflow_lock_review, docs_project_management_update_workflow_optimistic_concurrency, docs_project_management_update_workflow_idempotency_key [EXTRACTED 1.00]
- **VeriSynth Core Verification, Gate & Privacy Invariants** — agents_non_negotiable_rules, docs_planning_prd_code_counting_rule, docs_planning_prd_review_gate, docs_planning_prd_polite_hypothetical_rule, docs_planning_prd_weak_signal_rule, docs_planning_trd_deterministic_quote_verification, docs_planning_trd_local_pii_scrub [EXTRACTED 1.00]
- **Free-Tier Resilience, Failover, and Recovery Pipeline** — docs_delivery_demo_guide_google_ai_studio, docs_delivery_demo_guide_groq, docs_delivery_demo_guide_openrouter_free, docs_delivery_demo_guide_ollama_local, docs_quality_edge_cases_resilience_failover_cases, docs_quality_error_handling_pipeline_stage_recovery, docs_operations_performance_budget_free_tier_limits, docs_operations_production_readiness_reliability_gate, docs_quality_acceptance_criteria_a9_provider_failover [INFERRED 0.85]
- **Anti-Hallucination Counting, Verification, and Review Gate Guardrails** — docs_development_agent_prompts_t_010_database_and_repositories_counting_and_verdicts, docs_development_agent_prompts_t_014_extract_stage_prompt_hardened_extraction, docs_development_agent_prompts_t_015_verify_stage_deterministic_verification, docs_development_agent_prompts_t_020_cluster_and_hypothesis_audit_clustering_and_recount, docs_development_agent_prompts_t_021_review_apis_review_gate_endpoints, docs_development_agent_prompts_t_023_review_gate_ui_s4_workspace_and_actions, docs_development_agent_prompts_t_024_025_brief_and_audit_reverified_brief_pipeline [INFERRED 0.95]
- **Synthetic Benchmark Ground Truth Validation Loop** — docs_development_agent_prompts_t_016_benchmark_fixtures_synthetic_interviews, docs_development_agent_prompts_t_016_benchmark_fixtures_expected_counts_and_validator, docs_development_agent_prompts_t_014_extract_stage_prompt_hardened_extraction, docs_development_agent_prompts_t_015_verify_stage_deterministic_verification, docs_development_agent_prompts_t_020_cluster_and_hypothesis_audit_clustering_and_recount [INFERRED 0.95]
- **Ephemeral 24h Privacy and Token Security Model** — docs_operations_backup_recovery_ephemeral_24h_ttl, docs_quality_security_runtoken, docs_quality_security_ttl_and_scrub_verification, docs_operations_observability_structured_json_logging, docs_quality_known_issues_k1_pii_scrub_limits, docs_quality_known_issues_k11_no_accounts_token_access, docs_quality_acceptance_criteria_a11_delete_run [INFERRED 0.95]
- **Evidence Verification and Human Review Gate** — docs_delivery_demo_guide_human_judgment_principle, docs_quality_acceptance_criteria_a2_verified_quotes_only, docs_quality_acceptance_criteria_a3_sql_unique_counts, docs_quality_acceptance_criteria_a6_review_gate_lock, docs_quality_error_handling_fail_safely_principle, docs_quality_known_issues_k12_verbosity_bias, docs_quality_security_prompt_injection_defense, docs_quality_testing_strategy_expected_counts_ground_truth [INFERRED 0.95]
- **Free-Tier Environment and Provider Router Failover** — docs_development_dependencies_forbidden_packages, docs_development_environment_provider_credentials, docs_development_environment_model_env_variables, docs_development_agent_prompts_t_001_verify_free_models_console_verification, docs_development_agent_prompts_t_013_provider_router_failover_chain, docs_development_agent_prompts_t_013_provider_router_cooldown_repair_and_mock [INFERRED 0.95]
- **PII Scrubbing, No-Log Policy, Secret Hygiene, and TTL Purge** — docs_development_environment_startup_and_secret_rules, docs_development_agent_prompts_t_011_012_ingest_and_scrub_pii_scrubbing, docs_development_agent_prompts_t_013_provider_router_failover_chain, docs_development_agent_prompts_t_026_deployment_docker_purge_and_secret_scan, docs_development_agent_prompts_review_security_and_acceptance_audit_adversarial_probes [INFERRED 0.95]
- **Run-Scoped State & TTL Memory Lifecycle** — docs_architecture_database_schema_runs, docs_architecture_system_architecture_state_machine, docs_memory_memory_system_run_scoped_memory, docs_memory_memory_update_mutation_lifecycle, docs_memory_memory_update_write_rules, docs_design_ui_ux_specification_s7_expired [INFERRED 0.95]

## Communities (114 total, 32 thin omitted)

### Community 0 - "run_extract_stage"
Cohesion: 0.12
Nodes (11): _build_chunk_jobs(), build_extract_user_prompt(), _ChunkJob, _ChunkResult, ExtractStageResult, load_extract_prompt(), _load_turns_for_interview(), _persist_chunk_result() (+3 more)

### Community 1 - "Sequential Agent Prompt Execution Order"
Cohesion: 0.06
Nodes (72): Agent Prompts Guide (00_START_HERE), Sequential Agent Prompt Execution Order, Universal Session Starter, End-of-Task Verification, and Human Review, 8 Adversarial Security, Gate, and Grounding Audit Probes, Final Security and Acceptance Audit Prompt (REVIEW), Human Console Verification of Free-Tier Models and Quotas (D-007), T-001 Verify Free Models and Limits Prompt, Repository-Only Participant Counting and Pure Hypothesis Verdict Function (+64 more)

### Community 2 - "Provider Router (src/backend/llm/router.py)"
Cohesion: 0.13
Nodes (19): Stage 3: Transcribe (Audio Only), Gemini Free Tier (AI Studio), Groq Provider & Whisper, OpenRouter :free & Ollama Fallbacks, Versioned LLM Prompts (prompts/*.md), Provider Router (src/backend/llm/router.py), Backend Layout (src/backend/), System Component Topology (+11 more)

### Community 3 - "AI Disclosure Statement"
Cohesion: 0.25
Nodes (9): AI Disclosure Statement, Google AI Studio (Free Tier Primary LLM), OpenRouter (:free Fallback LLM), llm_usage & GET /runs/{id}/usage Endpoint, 12-Interview Token & Call Budget, Free-Model Compliance Gate, Security Readiness Gate, A12-A13 Free Runtime & Secret Cleanliness (+1 more)

### Community 4 - "Edge Cases Catalog (E1-E32)"
Cohesion: 0.19
Nodes (15): Responsible AI Section, Backup and Recovery Plan, Deployment Architecture (Free Tier Only), ENVIRONMENT.md Reference, Production Readiness Checklist, Feature Done Definition, Bug Tracking Process, TASK_TRACKER.md Reference (+7 more)

### Community 5 - "USER_FLOWS.md (End-to-End User Journeys)"
Cohesion: 0.12
Nodes (24): APP_FLOW.md (Routes, Guards & Global Navigation), Token & State Route Guards (X-Run-Token), S1 Landing Screen (/), S2 New Run Screen (/new), S3 Processing Screen (/runs/{id}/processing), S4 Review Gate Screen (/runs/{id}/review), S5 Final Brief Screen (/runs/{id}/brief), S6 Audit Log Screen (/runs/{id}/audit) (+16 more)

### Community 6 - "Public URL Release Gate (A1-A16)"
Cohesion: 0.17
Nodes (13): Quality Readiness Gate, A10 Brief .md & .json DB-Matched Exports, A14-A16 Keyboard, 375px Mobile & Unaided UX, A2 Verified Quotes Only (verified=1), A3 Deterministic SQL Unique-Participant Counts, A4 Weak-Signal Badge (< 30% Share), A5 Polite False Signal Isolation, A7-A8 Append-Only Audit Trail & 8s Undo (+5 more)

### Community 7 - "main.py"
Cohesion: 0.09
Nodes (5): _client_ip(), rate_limit(), _dependency(), get_health(), SlidingWindowRateLimiter

### Community 8 - "TRD.md (Technical Requirements Document)"
Cohesion: 0.13
Nodes (16): Non-Negotiable Product Rules, Code-Only Counting & Verified-Quote Rule, T4 Deterministic Substring Quote Verification & Scrubbed Offsets, TRD.md (Technical Requirements Document), Groq Rate-Limit & Latency Budget (<=2500 tok/chunk, <8000 TPM, <=4 min), T5 Local Pre-Network PII Scrubbing, T7/T9 Resumable Stage Persistence & 24h RUN_TTL_HOURS, T2 Strict LLM JSON Validation & <=2 Chunk Retries (+8 more)

### Community 9 - "AGENTS.md (Rules for AI Coding Agents)"
Cohesion: 0.15
Nodes (23): AGENTS.md (Rules for AI Coding Agents), Documentation-First Source of Truth Rule, Agent Engineering, Vertical-Slice & Granular Git Rules, gravitas.md (Always-On Pre-Task Agent Rule), Gravitas Pre-Task Grounding & Verification Workflow, CHANGELOG.md (Project Change History), D-007 (Open): Console-Verified Free Model IDs & Limits, MEMORY.md (Engineering Task Memory Log) (+15 more)

### Community 10 - "Review, Lock, Brief & Audit Endpoints"
Cohesion: 0.13
Nodes (22): Review, Lock, Brief & Audit Endpoints, Review Payload Shape, Stages 9-10: Brief & Export, Stage 8: Founder Review Gate, briefs Table, decisions Table (Append-Only Audit Log), llm_usage Table, run_events Table (+14 more)

### Community 11 - "DECISIONS.md (Architecture & Project Decisions)"
Cohesion: 0.14
Nodes (14): Weak-Signal Badge Rule (<30% Interviewees), MVP Deliverable Scope (Dec 15 Target), D-001: Build VeriSynth (Interview Synthesis), D-005 (Open): Free Backend Host Selection (HF Space vs Render), D-009: Light Theme Only ('Paper Trail'), D-010 (Open): SWR vs React Query, D-011: Tunable 30% Weak-Signal & Verdict Thresholds in Code, D-013 (Open): Optional Ollama Offline Fallback (+6 more)

### Community 12 - "UPDATE_WORKFLOW.md (State Mutations, Undo & Concurrency)"
Cohesion: 0.40
Nodes (6): UPDATE_WORKFLOW.md (State Mutations, Undo & Concurrency), 60s In-Memory Idempotency-Key Deduplication, Lock Review Mutation (Irreversible Freeze), Optimistic Locking (expected_version / 409 VERSION_CONFLICT), Review Theme Mutations (Approve, Reject, Rename, Merge, Split + 8s Undo), T-021: Review/Decision/Merge/Split/Lock APIs & Versioning

### Community 13 - "API Specification (REST, JSON)"
Cohesion: 0.20
Nodes (14): API Specification (REST, JSON), X-Run-Token Authentication, Database Schema (SQLite), SQLite & Excluded Persistence Infrastructure, Feature Specifications, Feature Why / What / How, Validation Rules, Constant-Time Run Token Access Control (+6 more)

### Community 14 - "VeriSynth Multi-Stage Synthesis Pipeline"
Cohesion: 0.18
Nodes (12): Should-Have Scope (Audio, Follow-Up Questions, CSV Export), D-002: FastAPI + Next.js + SQLite Stack, D-004: Free-Only Providers & Failover Order, D-006 (Open): Conditional Audio Support Gate, Groq Whisper Audio Transcription, VeriSynth Multi-Stage Synthesis Pipeline, Provider Failover Chain (Gemini -> Groq -> OpenRouter :free -> Ollama), fastapi==0.165.0 (+4 more)

### Community 15 - "Run Lifecycle & Demo Endpoints"
Cohesion: 0.25
Nodes (11): App-Level Rate Limits, Run Lifecycle & Demo Endpoints, Correctness Scope & Concurrency Cap, F1-F4 Setup, Ingestion, Scrub & Transcription Specs, F1: Run Setup with Hypotheses, F2: Interview Ingestion, F3: Local PII Scrub, F4: Optional Audio Transcription (+3 more)

### Community 16 - "Frontend Layout (src/frontend/)"
Cohesion: 0.14
Nodes (14): Idempotency & Optimistic Locking, Frontend Layout (src/frontend/), Key & Browser Security Boundaries, Next.js (App Router) + TypeScript + Tailwind, Accessibility, Motion & Editorial Voice, Paper Trail Color Tokens (tokens.css), Paper Trail UI Components, Design System — Paper Trail (+6 more)

### Community 17 - "docs/README.md (48-File Documentation Index)"
Cohesion: 0.22
Nodes (13): Team-Priced Discovery Tools (Dovetail, Condens, Looppanel), PRD.md (Product Requirements Document), Quote-Verified Evidence Matrix & Hypothesis Audit (F9), PRD Non-Goals (No Bots, CRM, Accounts, Sentiment, Paid APIs), Founder Review Gate (F8), SCOPE.md (MVP, Should-Have & Cut Order), Non-Cuttable Core & Priority Cut Order, Run Scale & Budget Boundaries (<=25 Interviews, <=60 Audio Min, $0) (+5 more)

### Community 18 - "Data Flow Specification"
Cohesion: 0.29
Nodes (7): Data Flow Specification, Data Flow Invariants, Integration Spec — Model Providers, Project Structure, System Architecture, Five Architecture Principles, Tech Stack

### Community 19 - "test_router.py"
Cohesion: 0.11
Nodes (22): load_settings(), summarize_llm_usage(), ProviderUnavailableError, clear_cooldowns(), ProviderRouter, ExtractClaimsResponse, test_brief_api_not_locked_and_template_fallback(), _down_router_factory() (+14 more)

### Community 21 - "ingest.py"
Cohesion: 0.11
Nodes (16): _classify_role(), compute_content_hash(), decode_text_bytes(), find_duplicate_participant(), ingest_interview(), IngestedInterview, IngestError, _is_binary_bytes() (+8 more)

### Community 22 - "HETIC AI Agents for Founders Challenge 2026"
Cohesion: 0.20
Nodes (10): 12-Interview Benchmark Success Metric (>=70% Measured Time Reduction), HETIC Judging Criteria Mapping (Time Saved, Human Judgment, Agent Design, Frugality, UX, Responsible AI), Concurrency Cap (3) & Free-Quota Assumptions, D-012: Synthetic Data Only for Public Demo, HETIC AI Agents for Founders Challenge 2026, VeriSynth Product Concept, T-003: Confirm Teammate Eligibility & Devpost Team, T-016: 12-Interview Synthetic Benchmark & expected_counts.json (+2 more)

### Community 23 - "LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28)"
Cohesion: 0.67
Nodes (3): LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28), Transcript Prompt Injection Defense, Backend Unit Tests (pytest & respx)

### Community 42 - "chunking.py"
Cohesion: 0.19
Nodes (8): chunk_turns(), _flush(), estimate_tokens(), _format_turn_line(), _split_oversized_turn(), TextChunk, TurnLike, test_chunk_turns_preserves_turns_and_caps_tokens()

### Community 43 - "Failover, Restart Recovery & Fallback Cases (E13-E15, E23, E25, E30-E32)"
Cohesion: 0.12
Nodes (17): Ollama (Local Open-Weight Offline Fallback), Recovery Scenarios Playbook, Dec 15 Scratch Redeploy Drill, Free-Tier Docker Backend Host (HF Space or Render), Decision D-005 (Backend Host Selection), Vercel Free Frontend (Next.js), Reliability Readiness Gate, A9 Provider Failover & UI Switch Note (+9 more)

### Community 44 - "run_verify_stage"
Cohesion: 0.18
Nodes (6): update_claim_verification(), _load_turns(), run_verify_stage(), VerifyResult, VerifyStageResult, test_run_verify_stage_updates_claims_and_logs_event()

### Community 45 - "Ephemeral 24h TTL Data Philosophy"
Cohesion: 0.33
Nodes (6): Non-User Asset Backups, Ephemeral 24h TTL Data Philosophy, Deployment Rollback Procedure, Structured JSON Stdout Logging, A11 Complete Run Row Deletion, Log Redaction, TTL Purge & Dependency Controls

### Community 46 - "router.py"
Cohesion: 0.16
Nodes (3): RouterMeta, parse_and_validate_json(), strip_json_fences()

### Community 47 - "Demo Guide and Devpost Submission"
Cohesion: 0.22
Nodes (11): Demo Guide and Devpost Submission, Groq (Free Tier Fallback LLM & Optional Whisper), Free-Tier Quota & Concurrency Drivers, Delivery Readiness Gate, Acceptance Criteria, FEATURE_SPECIFICATIONS.md Reference, PRD.md Reference, K9 No Audio Speaker Diarization (+3 more)

### Community 48 - "/health Endpoint"
Cohesion: 0.33
Nodes (6): Deployment Failure Handling, Keep-Alive & Judging Window (Dec 18 - Jan 8, 2027), Deployment Smoke Flow, /health Endpoint, Manual Monitoring Checklist (Free Tier), Operations Readiness Gate

### Community 49 - "run_events Diagnostic Log"
Cohesion: 0.29
Nodes (7): 4-Step Run Debug Procedure, run_events Diagnostic Log, Pipeline & UI Latency Targets, A1 One-Click Benchmark <= 4 min, Bug Severity Levels (S1-S4), Per-Stage Pipeline Error Recovery, Bug Regression & Main Branch CI Rule

### Community 52 - "logging.py"
Cohesion: 0.16
Nodes (7): purge_expired_runs(), lifespan(), _purge_loop(), get_logger(), log_structured(), redact_secrets(), short_run_hash()

### Community 53 - "get_connection"
Cohesion: 0.09
Nodes (21): get_connection(), init_db(), add_interview(), add_turns(), create_run(), hash_token(), list_claims(), cluster_db() (+13 more)

### Community 54 - "router.py"
Cohesion: 0.12
Nodes (6): parse_retry_after(), ProviderError, ProviderInvalidResponseError, ProviderRateLimitError, ProviderTransientError, GroqProvider

### Community 56 - "test_verify.py"
Cohesion: 0.13
Nodes (19): parse_turns(), _flush_turn(), ParsedTurn, verify_claim(), test_parse_turns_qa_and_multiline_offsets(), test_parse_turns_unlabeled_text_becomes_unknown(), _make_turns(), test_benchmark_seeded_quotes_verify_and_planted_fake_fails() (+11 more)

### Community 57 - "claims Table"
Cohesion: 0.21
Nodes (13): Stage 1: Ingest, Stage 7: SQL Recount, Stage 2: Local Scrub, Stage 5: Deterministic Verify, claims Table, Derived Participant Counts, hypotheses Table, interviews Table (+5 more)

### Community 58 - "package.json"
Cohesion: 0.12
Nodes (22): autoprefixer, eslint, eslint-config-next, postcss, prettier, @types/node, @types/react, @types/react-dom (+14 more)

### Community 59 - "verify.py"
Cohesion: 0.12
Nodes (8): count_words(), _find_quote_in_turns(), _resolve_turn_slice(), _normalize_char(), normalize_text(), normalize_with_map(), NormalizedText, test_normalize_offsets_round_trip()

### Community 60 - "scrub.py"
Cohesion: 0.24
Nodes (4): _overlaps(), _protect_spans(), _replace_outside_protected(), ScrubResult

### Community 61 - "MockProvider"
Cohesion: 0.16
Nodes (9): get_run(), lock_run_atomic(), MockProvider, brief_db(), _seed_locked_brief_run(), test_brief_fabricated_quote_and_wrong_number_rejected_regen_and_fallback(), test_brief_llm_input_isolation_and_rejected_appendix(), test_brief_requires_locked_run_not_locked() (+1 more)

### Community 63 - "runner.py"
Cohesion: 0.08
Nodes (22): transaction(), add_run_event(), list_interviews(), update_run_state(), AuditStageResult, run_audit_stage(), ClusterStageResult, run_extract_stage() (+14 more)

### Community 64 - "cluster.py"
Cohesion: 0.18
Nodes (6): ClusterThemesResponse, build_cluster_claim_payload(), build_cluster_user_prompt(), load_cluster_prompt(), _normalize_theme_description(), _normalize_theme_title()

### Community 65 - "merge_themes"
Cohesion: 0.10
Nodes (18): handle_repo_error(), decide_theme(), get_audit_log(), get_review_payload(), lock_review(), merge_themes(), rename_theme(), _require_review_readable() (+10 more)

### Community 66 - "Devpost Submission Package & Checklist"
Cohesion: 0.25
Nodes (9): Demo Video Script (2:45), Devpost Submission Package & Checklist, HETIC AI Agents for Founders Challenge 2026, Human Judgment Principle, README.md Reference, SYSTEM_ARCHITECTURE.md Reference, A6 Server-Enforced Review Gate Lock, Submission-Complete Definition (+1 more)

### Community 67 - "SectionAllowlist"
Cohesion: 0.16
Nodes (7): _mask_passthrough_phrases(), _resolve_section_text(), SectionAllowlist, _verify_and_mask_ids(), verify_brief_section(), _verify_numbers(), test_verify_brief_section_pure_rules()

### Community 68 - "Button"
Cohesion: 0.06
Nodes (45): ExpiredPage(), HomePage(), handleBenchmark(), ResponsibleAiModal(), ResponsibleAiModalProps, EvidencePanel(), EvidencePanelProps, groupClaimsByParticipant() (+37 more)

### Community 69 - "F12: Benchmark Pack"
Cohesion: 0.33
Nodes (6): Tests & Benchmark Fixtures Layout, F12-F13 Benchmark Pack & Provider Failover Specs, F12: Benchmark Pack, F13: Provider Failover, Screen S1: Landing (/), Synthetic Benchmark & Demo Data Policy

### Community 70 - "themes Table"
Cohesion: 0.50
Nodes (5): Stage 6: Cluster Themes, Stage 4: Extract Claims, theme_claims Table, themes Table, Scoped LLM Context Assembly

### Community 72 - "ExtractedClaimItem"
Cohesion: 0.19
Nodes (4): BriefNarrativeSection, BriefSingleSectionResponse, ExtractedClaimItem, ProposedThemeItem

### Community 73 - "Observability Specification"
Cohesion: 0.67
Nodes (4): INTEGRATION_SPEC.md Reference, Observability Specification, Performance Budget, TRD.md Reference

### Community 74 - "check_fixtures.py"
Cohesion: 0.29
Nodes (5): compute_hypothesis_verdict(), test_compute_hypothesis_verdict_rules(), _assert(), _check_quote_in_participant(), validate_fixtures()

### Community 75 - "AppContainer"
Cohesion: 0.18
Nodes (3): AppContainer, get_container(), get_db()

### Community 77 - "Settings"
Cohesion: 0.17
Nodes (6): Settings, list_run_events(), run_cluster_stage(), test_audit_stage_runs_sql_counts_and_verdicts(), test_cluster_filters_hallucinated_ids_dedups_and_buckets_orphans(), test_cluster_skips_llm_when_no_verified_claims()

### Community 78 - "types.ts"
Cohesion: 0.06
Nodes (65): handleStartAnalysis(), ReviewGateContent(), createIdempotencyKey(), createRun(), decideTheme(), deleteInterview(), encodeSegment(), fetchBriefMarkdown() (+57 more)

### Community 79 - "repositories.py"
Cohesion: 0.06
Nodes (39): add_llm_usage(), append_decision(), audit_hypotheses(), check_expected_version(), count_claims_by_verification(), count_decisions(), create_theme(), decide_theme_atomic() (+31 more)

### Community 80 - "audit/page.tsx"
Cohesion: 0.25
Nodes (15): ACTION_BADGE_MAP, asNum(), asStr(), AuditLogContent(), AuditLogPage(), AuditSkeleton(), buildThemeTitleMap(), csvSafeCell() (+7 more)

### Community 81 - "ApiDomainError"
Cohesion: 0.11
Nodes (9): start_benchmark_demo(), create_run(), CreateRunRequest, generate_run_token(), hash_run_token(), ApiDomainError, validate_consent(), validate_hypotheses() (+1 more)

### Community 82 - "add_interview"
Cohesion: 0.13
Nodes (5): add_interview(), delete_interview(), _next_participant_id(), _source_type_from_filename(), delete_interview()

### Community 83 - "new/page.tsx"
Cohesion: 0.15
Nodes (27): NewRunPage(), handleAddName(), handleAddPaste(), parseFileToDraft(), LocalDraftInterview, ALLOWED_EXTENSIONS, collectMissingStartRequirements(), countWords() (+19 more)

### Community 84 - "pipeline/brief.py"
Cohesion: 0.19
Nodes (15): _aggregate_models_used(), build_brief_llm_input(), _build_contradictions_allowlist(), _build_executive_allowlist(), build_method_note(), _build_regen_user_prompt(), _build_theme_allowlist(), generate_and_save_brief() (+7 more)

### Community 85 - "NvidiaProvider"
Cohesion: 0.16
Nodes (3): NvidiaProvider, NvidiaRateLimiter, test_nvidia_rate_limiter_delays_calls_beyond_rpm_limit()

### Community 86 - "test_api.py"
Cohesion: 0.08
Nodes (16): ConfigError, _parse_int(), read_dotenv_values(), create_app(), api_env(), _create_ready_5_run(), _mock_router_factory(), _factory() (+8 more)

### Community 87 - "@playwright/test"
Cohesion: 0.21
Nodes (5): @axe-core/playwright, @playwright/test, @axe-core/playwright@^4.10.2, @playwright/test@^1.51.1, MockTheme

### Community 88 - "get_run_status"
Cohesion: 0.18
Nodes (4): delete_run(), get_run_status(), retry_run(), start_run()

### Community 89 - "PipelineWorker"
Cohesion: 0.12
Nodes (3): PipelineWorker, test_in_process_worker_enforces_max_3_concurrent_runs(), _router_factory()

### Community 90 - "BaseModel"
Cohesion: 0.15
Nodes (6): DecisionRequest, LockReviewRequest, MergeThemesRequest, RenameThemeRequest, SplitGroupInput, SplitThemeRequest

### Community 92 - "processing/page.tsx"
Cohesion: 0.18
Nodes (18): buildStepperItems(), isTerminalReviewReady(), ProcessingContent(), ProcessingPage(), ProcessingSkeleton(), STAGE_SEQUENCE, STATE_STAGE_INDEX, Banner() (+10 more)

### Community 93 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 94 - "review/page.tsx"
Cohesion: 0.09
Nodes (20): lucide-react, next, react, swr, BRIEF_GENERATING_STEPS, BriefPage(), BriefPageContent(), BriefSkeleton() (+12 more)

### Community 97 - "IdempotencyStore"
Cohesion: 0.16
Nodes (3): IdempotencyStore, require_run_access(), verify_run_token()

### Community 98 - "eslint.config.mjs"
Cohesion: 0.25
Nodes (4): compat, __dirname, eslintConfig, __filename

### Community 99 - "layout.tsx"
Cohesion: 0.29
Nodes (4): inter, jetBrainsMono, metadata, sourceSerif4

### Community 100 - "BriefReportView.tsx"
Cohesion: 0.24
Nodes (7): BriefReportView(), BriefReportViewProps, formatPercent(), formatTimestamp(), GENERATED_BY_BADGE, VERDICT_BADGE_MAP, DecisionBriefPayload

### Community 102 - "Banner.tsx"
Cohesion: 0.25
Nodes (6): BANNER_CONFIG, BannerProps, BannerVariant, ButtonProps, ButtonVariant, VARIANT_CLASSES

### Community 103 - "scripts"
Cohesion: 0.25
Nodes (8): scripts, build, dev, format, lint, start, test:e2e, typecheck

### Community 104 - "dependencies"
Cohesion: 0.29
Nodes (7): react-dom, dependencies, lucide-react@^0.475.0, next@^15.5.0, react@^19.0.0, react-dom@^19.0.0, swr@^2.3.3

### Community 105 - "Task Skill Orchestrator"
Cohesion: 0.50
Nodes (3): Automatic Routing Table, Resolution Protocol, Task Skill Orchestrator

### Community 108 - "_assemble_evidence"
Cohesion: 0.33
Nodes (3): list_rejection_reasons(), list_unlabeled_ready_participants(), _assemble_evidence()

### Community 109 - "normalize_quote"
Cohesion: 0.47
Nodes (4): _mask_verified_quotes(), _check_double(), _check_single(), normalize_quote()

### Community 110 - "tailwindcss"
Cohesion: 0.50
Nodes (3): tailwindcss, tailwindcss@^3.4.17, config

### Community 111 - "MEMORY.md"
Cohesion: 0.50
Nodes (3): After every task or code change, Before starting, MEMORY.md

### Community 115 - "Provider"
Cohesion: 0.14
Nodes (3): LLMCallResult, Provider, build_providers()

## Ambiguous Edges - Review These
- `Transcript Ingest, Deduplication, and Speaker Label Parsing` → `Custom VTT Parser and Rate Limiter Preference`  [AMBIGUOUS]
  docs/development/agent-prompts/T-011-012_ingest_and_scrub.md · relation: conceptually_related_to
- `Next.js App Router Foundation, Design Tokens, and UI Primitives` → `Approved Frontend Packages (Next.js, React, Tailwind, Playwright)`  [AMBIGUOUS]
  docs/development/DEPENDENCIES.md · relation: conceptually_related_to
- `Constant-Time Run Token Auth, Optimistic Locking, Idempotency, and Transactional Decisions` → `Custom VTT Parser and Rate Limiter Preference`  [AMBIGUOUS]
  docs/development/agent-prompts/T-021_review_apis.md · relation: conceptually_related_to
- `Frontend Layout (src/frontend/)` → `Client State, Optimistic Overlay & Undo Buffer`  [AMBIGUOUS]
  docs/design/STATE_MANAGEMENT.md · relation: implements
- `docs/README.md (48-File Documentation Index)` → `T-010 SQLite Persistence & Code-Only Counting Implementation`  [AMBIGUOUS]
  docs/README.md · relation: conceptually_related_to
- `docs/README.md (48-File Documentation Index)` → `README.md (Root Placeholder)`  [AMBIGUOUS]
  README.md · relation: semantically_similar_to
- `Ollama (Local Open-Weight Offline Fallback)` → `Live-Provider Smoke Script (Dec 1, 12, 16)`  [AMBIGUOUS]
  docs/quality/TESTING_STRATEGY.md · relation: conceptually_related_to
- `Free-Tier Docker Backend Host (HF Space or Render)` → `Keep-Alive & Judging Window (Dec 18 - Jan 8, 2027)`  [AMBIGUOUS]
  docs/operations/DEPLOYMENT.md · relation: conceptually_related_to

## Knowledge Gaps
- **112 isolated node(s):** `verisynth`, `Universal Session Starter, End-of-Task Verification, and Human Review`, `Structured Logging and API Error Shape Standards`, `python-multipart`, `Stage 8: Founder Review Gate` (+107 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 639 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **32 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ProviderRouter` connect `test_router.py` to `cluster.py`, `run_extract_stage`, `SectionAllowlist`, `main.py`, `AppContainer`, `Settings`, `router.py`, `Provider`, `pipeline/brief.py`, `get_connection`, `router.py`, `test_api.py`, `PipelineWorker`, `MockProvider`, `runner.py`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 11 inferred relationships involving `ProviderRouter` (e.g. with `LLMCallResult` and `Provider`) actually correct?**
  _`ProviderRouter` has 11 INFERRED edges - model-reasoned connections that need verification._
- **What connects `verisynth`, `Universal Session Starter, End-of-Task Verification, and Human Review`, `Structured Logging and API Error Shape Standards` to the rest of the system?**
  _112 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `run_extract_stage` be split into smaller, more focused modules?**
  _Cohesion score 0.12318840579710146 - nodes in this community are weakly interconnected._
- **Why does `ApiDomainError` connect `ApiDomainError` to `merge_themes`, `IdempotencyStore`, `get_brief`, `main.py`, `add_interview`, `test_api.py`, `get_run_status`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Transcript Ingest, Deduplication, and Speaker Label Parsing` and `Custom VTT Parser and Rate Limiter Preference`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Next.js App Router Foundation, Design Tokens, and UI Primitives` and `Approved Frontend Packages (Next.js, React, Tailwind, Playwright)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._