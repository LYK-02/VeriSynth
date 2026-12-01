# Graph Report - VeriSynth  (2026-12-01)

## Corpus Check
- 165 files · ~78,681 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 3, .example 1)

## Summary
- 1565 nodes · 3681 edges · 119 communities (79 shown, 40 thin omitted)
- Extraction: 93% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 235 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6ba0d479`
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
- test_api.py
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
- run_pipeline
- Ephemeral 24h TTL Data Philosophy
- append_decision
- Demo Guide and Devpost Submission
- /health Endpoint
- run_events Diagnostic Log
- logging.py
- create_run
- router.py
- test_verify.py
- claims Table
- package.json
- verify.py
- scrub.py
- ProviderRouter
- LLMCallResult
- runner.py
- run_cluster_stage
- merge_themes
- Devpost Submission Package & Checklist
- HypothesisAuditSection.tsx
- Button
- F12: Benchmark Pack
- themes Table
- ExtractedClaimItem
- Observability Specification
- check_fixtures.py
- AppContainer
- parse_turns
- api.ts
- audit_hypotheses
- Any
- ApiDomainError
- add_interview
- new/page.tsx
- get_brief
- review.py
- get_connection
- test_runner.py
- get_run_status
- PipelineWorker
- count_theme_participants
- processing/page.tsx
- compilerOptions
- review/page.tsx
- OllamaProvider
- require_run_access
- eslint.config.mjs
- react
- json
- test_counts.py
- rate_limit
- NvidiaRateLimiter
- main.py
- Task Skill Orchestrator
- db_conn
- get_audit_log
- MEMORY.md
- read_dotenv_values
- complete

## God Nodes (most connected - your core abstractions)
1. `ProviderRouter` - 61 edges
2. `Settings` - 36 edges
3. `get_connection()` - 35 edges
4. `ApiDomainError` - 32 edges
5. `MockProvider` - 30 edges
6. `run_pipeline()` - 29 edges
7. `parse_turns()` - 28 edges
8. `ReviewGateContent()` - 27 edges
9. `create_app()` - 26 edges
10. `transaction()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `README.md (Root Placeholder)` --semantically_similar_to--> `docs/README.md (48-File Documentation Index)`  [AMBIGUOUS] [semantically similar]
  README.md → docs/README.md
- `Optimistic Locking (expected_version / 409 VERSION_CONFLICT)` --shares_data_with--> `T-010 SQLite Persistence & Code-Only Counting Implementation`  [INFERRED]
  docs/project-management/UPDATE_WORKFLOW.md → MEMORY.md
- `docs/README.md (48-File Documentation Index)` --conceptually_related_to--> `T-010 SQLite Persistence & Code-Only Counting Implementation`  [AMBIGUOUS]
  docs/README.md → MEMORY.md
- `test_health_headers_cors_and_startup_fail_fast()` --uses--> `ConfigError`  [INFERRED]
  tests/backend/test_api.py → src/backend/config.py
- `test_schema_normalizes_string_null_and_think_wrappers()` --uses--> `ClusterThemesResponse`  [INFERRED]
  tests/backend/test_router.py → src/backend/llm/schemas.py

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

## Communities (119 total, 40 thin omitted)

### Community 0 - "run_extract_stage"
Cohesion: 0.11
Nodes (12): _build_chunk_jobs(), build_extract_user_prompt(), _ChunkJob, _ChunkResult, ExtractStageResult, load_extract_prompt(), _load_turns_for_interview(), _persist_chunk_result() (+4 more)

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

### Community 7 - "test_api.py"
Cohesion: 0.18
Nodes (7): SlidingWindowRateLimiter, api_env(), _create_ready_5_run(), _ready_transcript(), test_review_gate_merge_split_rename_undo_lock_brief_audit_usage_and_delete(), test_run_creation_validation_auth_interviews_and_expiry(), _wait_until_state()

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
Cohesion: 0.27
Nodes (13): load_settings(), summarize_llm_usage(), ExtractClaimsResponse, test_5xx_retries_once_then_falls_back_and_all_fail_raises(), test_config_validation_and_provider_order(), test_default_timeout_propagated_to_provider_complete(), test_gemini_429_falls_back_to_groq_and_cooldown_honored(), test_groq_whisper_transcribe() (+5 more)

### Community 21 - "ingest.py"
Cohesion: 0.13
Nodes (12): _classify_role(), compute_content_hash(), decode_text_bytes(), find_duplicate_participant(), ingest_interview(), IngestedInterview, IngestError, _is_binary_bytes() (+4 more)

### Community 22 - "HETIC AI Agents for Founders Challenge 2026"
Cohesion: 0.20
Nodes (10): 12-Interview Benchmark Success Metric (>=70% Measured Time Reduction), HETIC Judging Criteria Mapping (Time Saved, Human Judgment, Agent Design, Frugality, UX, Responsible AI), Concurrency Cap (3) & Free-Quota Assumptions, D-012: Synthetic Data Only for Public Demo, HETIC AI Agents for Founders Challenge 2026, VeriSynth Product Concept, T-003: Confirm Teammate Eligibility & Devpost Team, T-016: 12-Interview Synthetic Benchmark & expected_counts.json (+2 more)

### Community 23 - "LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28)"
Cohesion: 0.67
Nodes (3): LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28), Transcript Prompt Injection Defense, Backend Unit Tests (pytest & respx)

### Community 42 - "chunking.py"
Cohesion: 0.21
Nodes (8): chunk_turns(), _flush(), estimate_tokens(), _format_turn_line(), _split_oversized_turn(), TextChunk, TurnLike, test_chunk_turns_preserves_turns_and_caps_tokens()

### Community 43 - "Failover, Restart Recovery & Fallback Cases (E13-E15, E23, E25, E30-E32)"
Cohesion: 0.12
Nodes (17): Ollama (Local Open-Weight Offline Fallback), Recovery Scenarios Playbook, Dec 15 Scratch Redeploy Drill, Free-Tier Docker Backend Host (HF Space or Render), Decision D-005 (Backend Host Selection), Vercel Free Frontend (Next.js), Reliability Readiness Gate, A9 Provider Failover & UI Switch Note (+9 more)

### Community 44 - "run_pipeline"
Cohesion: 0.16
Nodes (10): add_run_event(), list_interviews(), _fail_run(), _has_pending_audio(), mark_interrupted_runs(), PipelineStageError, _resolve_start_index(), _run_ingest_stage() (+2 more)

### Community 45 - "Ephemeral 24h TTL Data Philosophy"
Cohesion: 0.33
Nodes (6): Non-User Asset Backups, Ephemeral 24h TTL Data Philosophy, Deployment Rollback Procedure, Structured JSON Stdout Logging, A11 Complete Run Row Deletion, Log Redaction, TTL Purge & Dependency Controls

### Community 46 - "append_decision"
Cohesion: 0.12
Nodes (14): append_decision(), check_expected_version(), create_theme(), decide_theme_atomic(), get_theme(), list_decisions(), merge_themes_atomic(), rename_theme_atomic() (+6 more)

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
Cohesion: 0.20
Nodes (4): get_logger(), log_structured(), redact_secrets(), short_run_hash()

### Community 53 - "create_run"
Cohesion: 0.15
Nodes (13): add_interview(), add_turns(), create_run(), hash_token(), insert_claims(), cluster_db(), _seed_run_with_interviews(), test_audit_hypotheses_ignores_unverified_and_short() (+5 more)

### Community 54 - "router.py"
Cohesion: 0.13
Nodes (9): parse_retry_after(), Provider, ProviderError, ProviderInvalidResponseError, ProviderRateLimitError, ProviderTransientError, RouterMeta, GeminiProvider (+1 more)

### Community 56 - "test_verify.py"
Cohesion: 0.14
Nodes (14): count_words(), verify_claim(), test_benchmark_seeded_quotes_verify_and_planted_fake_fails(), test_cross_participant_attribution_rejected(), test_curly_quotes_case_double_spaces_and_dashes_still_verify(), test_exact_quote_verified_with_exact_offsets(), test_interviewer_quote_rejected(), test_length_boundaries_5_to_60_words() (+6 more)

### Community 57 - "claims Table"
Cohesion: 0.21
Nodes (13): Stage 1: Ingest, Stage 7: SQL Recount, Stage 2: Local Scrub, Stage 5: Deterministic Verify, claims Table, Derived Participant Counts, hypotheses Table, interviews Table (+5 more)

### Community 58 - "package.json"
Cohesion: 0.06
Nodes (40): autoprefixer, @axe-core/playwright, eslint, eslint-config-next, @playwright/test, postcss, prettier, react-dom (+32 more)

### Community 59 - "verify.py"
Cohesion: 0.18
Nodes (6): _normalize_char(), normalize_quote(), normalize_text(), normalize_with_map(), NormalizedText, test_normalize_offsets_round_trip()

### Community 60 - "scrub.py"
Cohesion: 0.19
Nodes (7): _overlaps(), _protect_spans(), _replace_outside_protected(), scrub_text(), ScrubResult, test_scrub_names_case_insensitive_whole_word_only(), test_scrub_removes_all_pii_types_and_preserves_labels()

### Community 61 - "ProviderRouter"
Cohesion: 0.11
Nodes (18): Settings, list_claims(), MockProvider, ProviderRouter, _mock_router_factory(), _factory(), test_health_headers_cors_and_startup_fail_fast(), test_retry_endpoint_demo_benchmark_and_rate_limiting() (+10 more)

### Community 62 - "LLMCallResult"
Cohesion: 0.11
Nodes (5): LLMCallResult, OpenAICompatibleProvider, NvidiaProvider, OpenRouterProvider, build_providers()

### Community 63 - "runner.py"
Cohesion: 0.13
Nodes (8): transaction(), AuditStageResult, run_audit_stage(), _load_turns(), run_verify_stage(), VerifyResult, VerifyStageResult, test_run_verify_stage_updates_claims_and_logs_event()

### Community 64 - "run_cluster_stage"
Cohesion: 0.18
Nodes (7): build_cluster_claim_payload(), build_cluster_user_prompt(), ClusterStageResult, load_cluster_prompt(), _normalize_theme_description(), _normalize_theme_title(), run_cluster_stage()

### Community 65 - "merge_themes"
Cohesion: 0.18
Nodes (10): handle_repo_error(), decide_theme(), lock_review(), merge_themes(), rename_theme(), _require_review_writable(), _serialize_theme_with_counts(), split_theme() (+2 more)

### Community 66 - "Devpost Submission Package & Checklist"
Cohesion: 0.25
Nodes (9): Demo Video Script (2:45), Devpost Submission Package & Checklist, HETIC AI Agents for Founders Challenge 2026, Human Judgment Principle, README.md Reference, SYSTEM_ARCHITECTURE.md Reference, A6 Server-Enforced Review Gate Lock, Submission-Complete Definition (+1 more)

### Community 67 - "HypothesisAuditSection.tsx"
Cohesion: 0.17
Nodes (13): lucide-react, HypothesisAuditSection(), HypothesisAuditSectionProps, VERDICT_BADGE_MAP, Badge(), BADGE_CONFIG, BadgeProps, BadgeVariant (+5 more)

### Community 68 - "Button"
Cohesion: 0.07
Nodes (32): EvidencePanel(), EvidencePanelProps, groupClaimsByParticipant(), MergeThemesModal(), MergeThemesModalProps, SHORTCUTS, ShortcutsModalProps, buildInitialGroups() (+24 more)

### Community 69 - "F12: Benchmark Pack"
Cohesion: 0.33
Nodes (6): Tests & Benchmark Fixtures Layout, F12-F13 Benchmark Pack & Provider Failover Specs, F12: Benchmark Pack, F13: Provider Failover, Screen S1: Landing (/), Synthetic Benchmark & Demo Data Policy

### Community 70 - "themes Table"
Cohesion: 0.50
Nodes (5): Stage 6: Cluster Themes, Stage 4: Extract Claims, theme_claims Table, themes Table, Scoped LLM Context Assembly

### Community 72 - "ExtractedClaimItem"
Cohesion: 0.18
Nodes (4): BriefNarrativeSection, ClusterThemesResponse, ExtractedClaimItem, ProposedThemeItem

### Community 73 - "Observability Specification"
Cohesion: 0.67
Nodes (4): INTEGRATION_SPEC.md Reference, Observability Specification, Performance Budget, TRD.md Reference

### Community 74 - "check_fixtures.py"
Cohesion: 0.43
Nodes (3): _assert(), _check_quote_in_participant(), validate_fixtures()

### Community 75 - "AppContainer"
Cohesion: 0.12
Nodes (4): AppContainer, get_container(), get_db(), IdempotencyStore

### Community 77 - "parse_turns"
Cohesion: 0.19
Nodes (9): parse_turns(), _flush_turn(), ParsedTurn, _find_quote_in_turns(), _resolve_turn_slice(), test_parse_turns_qa_and_multiline_offsets(), test_parse_turns_unlabeled_text_becomes_unknown(), test_parse_turns_vtt_preserves_timestamps_and_classifies_voices() (+1 more)

### Community 78 - "api.ts"
Cohesion: 0.09
Nodes (32): getApiBase(), getHealth(), parseErrorResponse(), ApiErrorEnvelope, ClaimStance, ClaimType, CreateRunRequest, CreateRunResponse (+24 more)

### Community 79 - "audit_hypotheses"
Cohesion: 0.08
Nodes (16): add_llm_usage(), audit_hypotheses(), count_claims_by_verification(), count_decisions(), count_ready_interviews(), delete_claims_for_run(), delete_interview(), delete_run() (+8 more)

### Community 80 - "Any"
Cohesion: 0.16
Nodes (9): get_brief(), get_interview(), get_run(), get_run_by_token(), list_unverified_claims(), lock_run_atomic(), _row_to_dict(), update_run_state() (+1 more)

### Community 81 - "ApiDomainError"
Cohesion: 0.11
Nodes (9): start_benchmark_demo(), create_run(), CreateRunRequest, generate_run_token(), hash_run_token(), ApiDomainError, validate_consent(), validate_hypotheses() (+1 more)

### Community 82 - "add_interview"
Cohesion: 0.16
Nodes (4): add_interview(), delete_interview(), _next_participant_id(), _source_type_from_filename()

### Community 83 - "new/page.tsx"
Cohesion: 0.16
Nodes (26): NewRunPage(), handleAddName(), handleAddPaste(), parseFileToDraft(), LocalDraftInterview, ALLOWED_EXTENSIONS, collectMissingStartRequirements(), countWords() (+18 more)

### Community 84 - "get_brief"
Cohesion: 0.23
Nodes (3): get_brief(), get_usage(), _render_stub_markdown()

### Community 85 - "review.py"
Cohesion: 0.13
Nodes (10): DecisionRequest, get_review_payload(), LockReviewRequest, MergeThemesRequest, RenameThemeRequest, _require_review_readable(), _serialize_claim(), _slice_quote_context() (+2 more)

### Community 86 - "get_connection"
Cohesion: 0.15
Nodes (6): get_connection(), init_db(), create_app(), lifespan(), _purge_loop(), db_conn()

### Community 87 - "test_runner.py"
Cohesion: 0.18
Nodes (8): ProviderUnavailableError, _fail_cluster(), _build_benchmark_planted_handler(), test_benchmark_end_to_end_reaches_awaiting_review_and_matches_expected_counts(), test_failed_and_interrupted_runs_resume_at_failed_stage_without_reextracting(), _failing_cluster_handler(), _ok_handler(), _resume_verify_only_cluster()

### Community 88 - "get_run_status"
Cohesion: 0.18
Nodes (4): delete_run(), get_run_status(), retry_run(), start_run()

### Community 89 - "PipelineWorker"
Cohesion: 0.14
Nodes (3): PipelineResult, PipelineWorker, test_in_process_worker_enforces_max_3_concurrent_runs()

### Community 90 - "count_theme_participants"
Cohesion: 0.17
Nodes (6): _build_stub_brief_payload(), count_theme_participants(), link_theme_claims(), list_claims_for_active_themes(), list_themes(), test_distinct_participant_counting_and_weak_flag()

### Community 92 - "processing/page.tsx"
Cohesion: 0.11
Nodes (31): next, ExpiredPage(), HomePage(), handleBenchmark(), buildStepperItems(), isTerminalReviewReady(), ProcessingContent(), ProcessingPage() (+23 more)

### Community 93 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 94 - "review/page.tsx"
Cohesion: 0.20
Nodes (23): handleStartAnalysis(), ReviewGateContent(), ReviewGatePage(), ReviewSkeleton(), ToastState, ViewportTier, ShortcutsModal(), Toast() (+15 more)

### Community 98 - "eslint.config.mjs"
Cohesion: 0.25
Nodes (4): compat, __dirname, eslintConfig, __filename

### Community 99 - "react"
Cohesion: 0.12
Nodes (12): react, swr, inter, jetBrainsMono, metadata, sourceSerif4, CardProps, dependencies (+4 more)

### Community 100 - "json"
Cohesion: 0.33
Nodes (3): parse_and_validate_json(), strip_json_fences(), test_schema_normalizes_string_null_and_think_wrappers()

### Community 101 - "test_counts.py"
Cohesion: 0.22
Nodes (4): compute_hypothesis_verdict(), list_run_events(), test_compute_hypothesis_verdict_rules(), test_one_active_theme_per_claim_and_transaction_rollback()

### Community 102 - "rate_limit"
Cohesion: 0.33
Nodes (3): _client_ip(), rate_limit(), _dependency()

### Community 104 - "main.py"
Cohesion: 0.09
Nodes (3): get_health(), ConfigError, _parse_int()

### Community 105 - "Task Skill Orchestrator"
Cohesion: 0.50
Nodes (3): Automatic Routing Table, Resolution Protocol, Task Skill Orchestrator

### Community 108 - "db_conn"
Cohesion: 0.33
Nodes (3): clear_cooldowns(), db_conn(), _reset_cooldowns()

### Community 111 - "MEMORY.md"
Cohesion: 0.50
Nodes (3): After every task or code change, Before starting, MEMORY.md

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
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 584 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **40 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ProviderRouter` connect `ProviderRouter` to `.complete_json`, `run_extract_stage`, `run_cluster_stage`, `test_api.py`, `main.py`, `AppContainer`, `run_pipeline`, `test_router.py`, `logging.py`, `router.py`, `test_runner.py`, `get_connection`, `PipelineWorker`, `LLMCallResult`, `runner.py`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `ProviderRouter` (e.g. with `AppContainer` and `LLMCallResult`) actually correct?**
  _`ProviderRouter` has 12 INFERRED edges - model-reasoned connections that need verification._
- **What connects `verisynth`, `Universal Session Starter, End-of-Task Verification, and Human Review`, `Structured Logging and API Error Shape Standards` to the rest of the system?**
  _112 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `run_extract_stage` be split into smaller, more focused modules?**
  _Cohesion score 0.11083743842364532 - nodes in this community are weakly interconnected._
- **Why does `MEMORY.md (Engineering Task Memory Log)` connect `AGENTS.md (Rules for AI Coding Agents)` to `docs/README.md (48-File Documentation Index)`, `API Specification (REST, JSON)`?**
  _High betweenness centrality (0.015) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Transcript Ingest, Deduplication, and Speaker Label Parsing` and `Custom VTT Parser and Rate Limiter Preference`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Next.js App Router Foundation, Design Tokens, and UI Primitives` and `Approved Frontend Packages (Next.js, React, Tailwind, Playwright)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._