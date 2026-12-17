# Graph Report - VeriSynth  (2026-12-17)

## Corpus Check
- 192 files · ~117,886 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: (none) 6, .woff2 4, .example 1)

## Summary
- 1950 nodes · 4764 edges · 132 communities (87 shown, 45 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 266 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3b054776`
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
- MockProvider
- TRD.md (Technical Requirements Document)
- runner.py
- Review, Lock, Brief & Audit Endpoints
- DECISIONS.md (Architecture & Project Decisions)
- ProviderRouter
- API Specification (REST, JSON)
- app/page.tsx
- Run Lifecycle & Demo Endpoints
- verify.py
- docs/README.md (48-File Documentation Index)
- Architecture Diagram & Trust Boundaries
- test_router.py
- transcribe.py
- review/page.tsx
- BriefReportView.tsx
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
- @playwright/test
- Ephemeral 24h TTL Data Philosophy
- ui/index.ts
- Demo Guide and Devpost Submission
- requirements.txt (Pinned Backend Dependencies)
- run_events Diagnostic Log
- repositories.py
- ProviderUnavailableError
- ProviderRateLimitError
- test_verify.py
- claims Table
- package.json
- verify.py
- test_scrub.py
- time_report.py
- test_counts.py
- transaction
- decisions Table (Append-Only Audit Log)
- merge_themes
- Devpost Submission Package & Checklist
- repositories.py
- Button
- F12: Benchmark Pack
- transcribe.py
- backend
- Human Action Checklist (Pre-Submission)
- check_fixtures.py
- build_providers
- Code-Only Counting & Verified-Quote Rule
- types.ts
- scripts
- F5-F7 Extraction, Verification & Clustering Specs
- ApiDomainError
- LLMCallResult
- new/page.tsx
- pipeline/brief.py
- NvidiaRateLimiter
- Settings
- Paper Trail UI Components
- Settings
- get_health
- run_audit_stage
- VeriSynth — Detailed Presentation Plan & Storyboard
- compilerOptions
- audit/page.tsx
- Groq (Free Tier Fallback LLM & Optional Whisper)
- PipelineWorker
- eslint.config.mjs
- layout.tsx
- Recovery Scenarios Playbook
- interviews.py
- router.py
- get_brief
- /health Endpoint
- Task Skill Orchestrator
- tailwindcss
- AppContainer
- OpenAICompatibleProvider
- MEMORY.md
- IdempotencyStore
- ingest.py
- GeminiProvider
- dependencies
- OllamaProvider
- api/brief.py
- list_run_events
- .db_lock
- get_db
- require_run_access
- submission_checklist.md
- Demo Guide and Devpost Submission
- themes Table
- ConfigError
- parse_and_validate_json
- 1. Separation of Responsibilities
- _reset_cooldowns
- _router_factory

## God Nodes (most connected - your core abstractions)
1. `ProviderRouter` - 79 edges
2. `Settings` - 46 edges
3. `get_connection()` - 44 edges
4. `MockProvider` - 41 edges
5. `generate_and_save_brief()` - 37 edges
6. `init_db()` - 35 edges
7. `create_app()` - 33 edges
8. `load_settings()` - 31 edges
9. `ApiDomainError` - 31 edges
10. `parse_turns()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `README.md (Root Placeholder)` --semantically_similar_to--> `docs/README.md (48-File Documentation Index)`  [AMBIGUOUS] [semantically similar]
  README.md → docs/README.md
- `3. Component Summary (Verified in Code)` --references--> `normalize_with_map()`  [INFERRED]
  docs/delivery/devpost/architecture_diagram.md → src/backend/util/normalize.py
- `3. Known Limitations, Bias & Honest Mitigations (`KNOWN_ISSUES.md` `K1`–`K12`)` --references--> `mark_interrupted_runs()`  [INFERRED]
  docs/delivery/devpost/responsible_ai.md → src/backend/pipeline/runner.py
- `8. Slide-by-Slide Presentation Blueprint (11 Slides · ~3–5 Minutes)` --references--> `verify_brief_section()`  [INFERRED]
  docs/delivery/PRESENTATION_PLAN.md → src/backend/pipeline/brief.py
- `Challenge 2: Keeping LLMs from Smoothing Quotes or Inventing Stats in the Final Brief (`T-024`)` --references--> `verify_brief_section()`  [INFERRED]
  docs/delivery/PRESENTATION_PLAN.md → src/backend/pipeline/brief.py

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

## Communities (132 total, 45 thin omitted)

### Community 0 - "run_extract_stage"
Cohesion: 0.17
Nodes (9): _build_chunk_jobs(), build_extract_user_prompt(), _ChunkJob, _ChunkResult, _load_turns_for_interview(), _persist_chunk_result(), resolve_hypothesis_id(), _consume_result() (+1 more)

### Community 1 - "Sequential Agent Prompt Execution Order"
Cohesion: 0.06
Nodes (72): Agent Prompts Guide (00_START_HERE), Sequential Agent Prompt Execution Order, Universal Session Starter, End-of-Task Verification, and Human Review, 8 Adversarial Security, Gate, and Grounding Audit Probes, Final Security and Acceptance Audit Prompt (REVIEW), Human Console Verification of Free-Tier Models and Quotas (D-007), T-001 Verify Free Models and Limits Prompt, Repository-Only Participant Counting and Pure Hypothesis Verdict Function (+64 more)

### Community 2 - "Provider Router (src/backend/llm/router.py)"
Cohesion: 0.23
Nodes (12): Stage 3: Transcribe (Audio Only), Gemini Free Tier (AI Studio), Groq Provider & Whisper, OpenRouter :free & Ollama Fallbacks, Versioned LLM Prompts (prompts/*.md), Provider Router (src/backend/llm/router.py), Backend Layout (src/backend/), System Component Topology (+4 more)

### Community 3 - "AI Disclosure Statement"
Cohesion: 0.25
Nodes (9): AI Disclosure Statement, Google AI Studio (Free Tier Primary LLM), OpenRouter (:free Fallback LLM), llm_usage & GET /runs/{id}/usage Endpoint, 12-Interview Token & Call Budget, Free-Model Compliance Gate, Security Readiness Gate, A12-A13 Free Runtime & Secret Cleanliness (+1 more)

### Community 4 - "Edge Cases Catalog (E1-E32)"
Cohesion: 0.16
Nodes (17): Responsible AI Section, Backup and Recovery Plan, Deployment Architecture (Free Tier Only), ENVIRONMENT.md Reference, Production Readiness Checklist, Feature Done Definition, Bug Tracking Process, Bug Severity Levels (S1-S4) (+9 more)

### Community 5 - "USER_FLOWS.md (End-to-End User Journeys)"
Cohesion: 0.10
Nodes (30): APP_FLOW.md (Routes, Guards & Global Navigation), Token & State Route Guards (X-Run-Token), S1 Landing Screen (/), S2 New Run Screen (/new), S3 Processing Screen (/runs/{id}/processing), S4 Review Gate Screen (/runs/{id}/review), S5 Final Brief Screen (/runs/{id}/brief), S6 Audit Log Screen (/runs/{id}/audit) (+22 more)

### Community 6 - "Public URL Release Gate (A1-A16)"
Cohesion: 0.17
Nodes (13): Quality Readiness Gate, A10 Brief .md & .json DB-Matched Exports, A14-A16 Keyboard, 375px Mobile & Unaided UX, A2 Verified Quotes Only (verified=1), A3 Deterministic SQL Unique-Participant Counts, A4 Weak-Signal Badge (< 30% Share), A5 Polite False Signal Isolation, A7-A8 Append-Only Audit Trail & 8s Undo (+5 more)

### Community 7 - "MockProvider"
Cohesion: 0.08
Nodes (27): init_db(), add_interview(), add_turns(), create_run(), hash_token(), list_claims(), summarize_llm_usage(), MockProvider (+19 more)

### Community 8 - "TRD.md (Technical Requirements Document)"
Cohesion: 0.09
Nodes (23): Non-Negotiable Product Rules, Founder Review Gate (F8), Non-Cuttable Core & Priority Cut Order, Should-Have Scope (Audio, Follow-Up Questions, CSV Export), TRD.md (Technical Requirements Document), Groq Rate-Limit & Latency Budget (<=2500 tok/chunk, <8000 TPM, <=4 min), T5 Local Pre-Network PII Scrubbing, T7/T9 Resumable Stage Persistence & 24h RUN_TTL_HOURS (+15 more)

### Community 10 - "Review, Lock, Brief & Audit Endpoints"
Cohesion: 0.21
Nodes (12): Idempotency & Optimistic Locking, Review, Lock, Brief & Audit Endpoints, Review Payload Shape, Stages 9-10: Brief & Export, briefs Table, llm_usage Table, run_events Table, runs Table (+4 more)

### Community 11 - "DECISIONS.md (Architecture & Project Decisions)"
Cohesion: 0.08
Nodes (26): AGENTS.md (Rules for AI Coding Agents), Documentation-First Source of Truth Rule, Agent Engineering, Vertical-Slice & Granular Git Rules, Integration Spec — Model Providers, Tech Stack, 1. Runtime Models, Providers & Tools, 2. Benchmark `/api/runs/{id}/usage` Measurements (3-Run Disclosure Log), 3. Declaration of AI-Assisted Building (+18 more)

### Community 12 - "ProviderRouter"
Cohesion: 0.12
Nodes (6): ProviderRouter, _factory(), test_default_timeout_propagated_to_provider_complete(), complete(), test_key_without_model_is_unhealthy_and_quotes_stripped(), _factory()

### Community 13 - "API Specification (REST, JSON)"
Cohesion: 0.11
Nodes (24): API Specification (REST, JSON), X-Run-Token Authentication, Data Flow Specification, Data Flow Invariants, Database Schema (SQLite), Project Structure, System Architecture, Five Architecture Principles (+16 more)

### Community 14 - "app/page.tsx"
Cohesion: 0.14
Nodes (14): next, react, HomePage(), handleBenchmark(), STEP_ICONS, AppShellProps, ReviewSpecimen(), ResponsibleAiModal() (+6 more)

### Community 15 - "Run Lifecycle & Demo Endpoints"
Cohesion: 0.29
Nodes (10): App-Level Rate Limits, Run Lifecycle & Demo Endpoints, Correctness Scope & Concurrency Cap, F1-F4 Setup, Ingestion, Scrub & Transcription Specs, F1: Run Setup with Hypotheses, F2: Interview Ingestion, F3: Local PII Scrub, F4: Optional Audio Transcription (+2 more)

### Community 16 - "verify.py"
Cohesion: 0.13
Nodes (10): _flush_turn(), ParsedTurn, count_words(), _find_quote_in_turns(), _load_turns(), _resolve_turn_slice(), run_verify_stage(), VerifyResult (+2 more)

### Community 17 - "docs/README.md (48-File Documentation Index)"
Cohesion: 0.28
Nodes (9): Team-Priced Discovery Tools (Dovetail, Condens, Looppanel), PRD.md (Product Requirements Document), Quote-Verified Evidence Matrix & Hypothesis Audit (F9), PRD Non-Goals (No Bots, CRM, Accounts, Sentiment, Paid APIs), Anti-Persona: Enterprise Research Teams, USER_PERSONAS.md (Personas & Anti-Persona), Persona P1: Aisha (Solo Pre-Seed Founder), D-001: Build VeriSynth (Interview Synthesis) (+1 more)

### Community 18 - "Architecture Diagram & Trust Boundaries"
Cohesion: 0.29
Nodes (7): 1. System Architecture & Trust Boundaries (Mermaid), 2. Run State & Human Gate Sequence, 3. Component Summary (Verified in Code), 4. Exporting PNG / SVG for Devpost Upload, Architecture Diagram & Trust Boundaries, Option A — Mermaid CLI (`mmdc`, crisp high-DPI PNG), Option B — Excalidraw (recommended for editorial layout)

### Community 19 - "test_router.py"
Cohesion: 0.18
Nodes (17): _clean_env(), load_settings(), read_dotenv_values(), ExtractClaimsResponse, test_5xx_retries_once_then_falls_back_and_all_fail_raises(), test_config_validation_and_provider_order(), test_gemini_429_falls_back_to_groq_and_cooldown_honored(), test_groq_whisper_transcribe() (+9 more)

### Community 20 - "transcribe.py"
Cohesion: 0.12
Nodes (24): clear_cooldowns(), _find_mp4_mvhd_duration(), _m4a_duration_seconds(), _mp3_duration_seconds(), _skip_id3v2(), validate_audio_bytes(), _wav_duration_seconds(), audio_client() (+16 more)

### Community 21 - "review/page.tsx"
Cohesion: 0.09
Nodes (38): handleStartAnalysis(), ReviewGateContent(), ReviewGatePage(), ReviewSkeleton(), ToastState, ViewportTier, ApiClientError, createIdempotencyKey() (+30 more)

### Community 22 - "BriefReportView.tsx"
Cohesion: 0.27
Nodes (7): BriefReportView(), BriefReportViewProps, formatPercent(), formatTimestamp(), GENERATED_BY_BADGE, VERDICT_BADGE_MAP, DecisionBriefPayload

### Community 23 - "LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28)"
Cohesion: 0.67
Nodes (3): LLM Output, Quote Verification & Prompt Injection Cases (E8-E12, E28), Transcript Prompt Injection Defense, Backend Unit Tests (pytest & respx)

### Community 42 - "chunking.py"
Cohesion: 0.21
Nodes (8): chunk_turns(), _flush(), estimate_tokens(), _format_turn_line(), _split_oversized_turn(), TextChunk, TurnLike, test_chunk_turns_preserves_turns_and_caps_tokens()

### Community 43 - "Failover, Restart Recovery & Fallback Cases (E13-E15, E23, E25, E30-E32)"
Cohesion: 0.18
Nodes (11): Ollama (Local Open-Weight Offline Fallback), Reliability Readiness Gate, A9 Provider Failover & UI Switch Note, Input & Interview Validation Cases (E1-E5, E22), Failover, Restart Recovery & Fallback Cases (E13-E15, E23, E25, E30-E32), Review Concurrency, Idempotency & Session Cases (E16-E21, E24, E26-E27, E29), HTTP Error Codes Catalog, K1 PII Scrub Regex Limits (+3 more)

### Community 44 - "@playwright/test"
Cohesion: 0.23
Nodes (4): @axe-core/playwright, @playwright/test, @playwright/test@^1.51.1, MockTheme

### Community 45 - "Ephemeral 24h TTL Data Philosophy"
Cohesion: 0.33
Nodes (6): Non-User Asset Backups, Ephemeral 24h TTL Data Philosophy, Deployment Rollback Procedure, Structured JSON Stdout Logging, A11 Complete Run Row Deletion, Log Redaction, TTL Purge & Dependency Controls

### Community 46 - "ui/index.ts"
Cohesion: 0.09
Nodes (19): MergeThemesModal(), MergeThemesModalProps, SHORTCUTS, ShortcutsModal(), ShortcutsModalProps, buildInitialGroups(), LocalSplitGroup, SplitThemeDrawer() (+11 more)

### Community 47 - "Demo Guide and Devpost Submission"
Cohesion: 0.18
Nodes (10): 1. Benchmark Trial Protocol, 2. Measured Results So Far, 3. How This Report Will Be Populated After Trials (`T-030`), Status: **Not yet measured (awaiting 2-reviewer human stopwatch runs)**, Time-Saved Report (`T-030`), CSV / JSON Input Format for `scripts/time_report.py`, Fill-in Trial Log, Protocol (+2 more)

### Community 48 - "requirements.txt (Pinned Backend Dependencies)"
Cohesion: 0.16
Nodes (22): gravitas.md (Always-On Pre-Task Agent Rule), Gravitas Pre-Task Grounding & Verification Workflow, CHANGELOG.md (Project Change History), D-002: FastAPI + Next.js + SQLite Stack, docs/README.md (48-File Documentation Index), MEMORY.md (Engineering Task Memory Log), Workspace Skills Consolidation (.agents/skills/), T-010 SQLite Persistence & Code-Only Counting Implementation (+14 more)

### Community 49 - "run_events Diagnostic Log"
Cohesion: 0.40
Nodes (5): 4-Step Run Debug Procedure, run_events Diagnostic Log, Pipeline & UI Latency Targets, A1 One-Click Benchmark <= 4 min, Per-Stage Pipeline Error Recovery

### Community 52 - "repositories.py"
Cohesion: 0.08
Nodes (13): add_llm_usage(), count_decisions(), delete_claims_for_run(), delete_interview(), delete_run(), delete_themes_for_run(), get_run_by_token(), purge_expired_run_ids() (+5 more)

### Community 53 - "ProviderUnavailableError"
Cohesion: 0.22
Nodes (6): ProviderUnavailableError, _fail_cluster(), brief_db(), test_brief_api_not_locked_and_template_fallback(), _down_router_factory(), _failing_cluster_handler()

### Community 54 - "ProviderRateLimitError"
Cohesion: 0.13
Nodes (5): parse_retry_after(), ProviderInvalidResponseError, ProviderRateLimitError, ProviderTransientError, _burst_handler()

### Community 56 - "test_verify.py"
Cohesion: 0.14
Nodes (17): parse_turns(), verify_claim(), test_parse_turns_qa_and_multiline_offsets(), test_parse_turns_unlabeled_text_becomes_unknown(), _make_turns(), test_benchmark_seeded_quotes_verify_and_planted_fake_fails(), test_cross_participant_attribution_rejected(), test_curly_quotes_case_double_spaces_and_dashes_still_verify() (+9 more)

### Community 57 - "claims Table"
Cohesion: 0.21
Nodes (13): Stage 1: Ingest, Stage 7: SQL Recount, Stage 2: Local Scrub, Stage 5: Deterministic Verify, claims Table, Derived Participant Counts, hypotheses Table, interviews Table (+5 more)

### Community 58 - "package.json"
Cohesion: 0.12
Nodes (23): autoprefixer, eslint, eslint-config-next, postcss, prettier, @types/node, @types/react, @types/react-dom (+15 more)

### Community 59 - "verify.py"
Cohesion: 0.20
Nodes (5): _normalize_char(), normalize_text(), normalize_with_map(), NormalizedText, test_normalize_offsets_round_trip()

### Community 60 - "test_scrub.py"
Cohesion: 0.18
Nodes (8): _overlaps(), _protect_spans(), _replace_outside_protected(), scrub_text(), ScrubResult, test_parse_turns_vtt_preserves_timestamps_and_classifies_voices(), test_scrub_names_case_insensitive_whole_word_only(), test_scrub_removes_all_pii_types_and_preserves_labels()

### Community 61 - "time_report.py"
Cohesion: 0.13
Nodes (17): _breakdown_row(), DurationStats, _escape_cell(), _fmt_min(), _fmt_range(), load_trials(), main(), _parse_optional_float() (+9 more)

### Community 62 - "test_counts.py"
Cohesion: 0.13
Nodes (8): audit_hypotheses(), compute_hypothesis_verdict(), insert_claims(), list_hypotheses(), db_conn(), test_audit_hypotheses_ignores_unverified_and_short(), test_compute_hypothesis_verdict_rules(), test_one_active_theme_per_claim_and_transaction_rollback()

### Community 63 - "transaction"
Cohesion: 0.11
Nodes (19): transaction(), add_run_event(), get_run(), list_interviews(), lock_run_atomic(), update_run_state(), utc_now_iso(), _fail_run() (+11 more)

### Community 64 - "decisions Table (Append-Only Audit Log)"
Cohesion: 0.24
Nodes (10): Stage 8: Founder Review Gate, decisions Table (Append-Only Audit Log), F8-F11 Review Gate, Audit & Brief Specs, F11: Audit Log, F8: Founder Review Gate, F9: Hypothesis Audit, Screen S4: Review Gate (/runs/{id}/review), Screen S6: Audit Log (/runs/{id}/audit) (+2 more)

### Community 65 - "merge_themes"
Cohesion: 0.09
Nodes (19): handle_repo_error(), decide_theme(), DecisionRequest, get_audit_log(), lock_review(), LockReviewRequest, merge_themes(), MergeThemesRequest (+11 more)

### Community 66 - "Devpost Submission Package & Checklist"
Cohesion: 0.25
Nodes (9): Demo Video Script (2:45), Devpost Submission Package & Checklist, HETIC AI Agents for Founders Challenge 2026, Human Judgment Principle, README.md Reference, SYSTEM_ARCHITECTURE.md Reference, A6 Server-Enforced Review Gate Lock, Submission-Complete Definition (+1 more)

### Community 67 - "repositories.py"
Cohesion: 0.09
Nodes (23): append_decision(), check_expected_version(), create_theme(), decide_theme_atomic(), get_brief(), get_interview(), get_theme(), link_theme_claims() (+15 more)

### Community 68 - "Button"
Cohesion: 0.06
Nodes (38): lucide-react, ExpiredPage(), EvidencePanel(), EvidencePanelProps, groupClaimsByParticipant(), HypothesisAuditSection(), HypothesisAuditSectionProps, VERDICT_BADGE_MAP (+30 more)

### Community 69 - "F12: Benchmark Pack"
Cohesion: 0.33
Nodes (6): Tests & Benchmark Fixtures Layout, F12-F13 Benchmark Pack & Provider Failover Specs, F12: Benchmark Pack, F13: Provider Failover, Screen S1: Landing (/), Synthetic Benchmark & Demo Data Policy

### Community 70 - "transcribe.py"
Cohesion: 0.16
Nodes (10): default_audio_dir(), delete_run_audio_dir(), delete_staged_audio_file(), find_staged_audio_file(), is_audio_enabled(), _run_audio_dir(), run_transcribe_stage(), stage_audio_file() (+2 more)

### Community 72 - "backend"
Cohesion: 0.10
Nodes (20): build, env_file, environment, healthcheck, ports, restart, volumes, context (+12 more)

### Community 73 - "Human Action Checklist (Pre-Submission)"
Cohesion: 0.22
Nodes (9): Human Action Checklist (Pre-Submission), Step 1 — Push Local Commits to GitHub, Step 2 — `T-001` Verify Free-Tier Models, Limits & Terms (`D-007`, `D-014`), Step 3 — `T-003` Team Eligibility & Devpost Registration, Step 4 — `T-026` Deploy to Free Hosts & Run Live Smoke Test (`D-005`), Step 5 — `T-030` Run 2-Person Stopwatch Trials & Generate Report, Step 6 — `T-033` Finalize Devpost Live `/usage` Numbers & Architecture PNG, Step 7 — `T-034` Record & Upload Demo Video (`≤ 3 min`) (+1 more)

### Community 74 - "check_fixtures.py"
Cohesion: 0.43
Nodes (3): _assert(), _check_quote_in_participant(), validate_fixtures()

### Community 75 - "build_providers"
Cohesion: 0.13
Nodes (5): Challenge 1: Hybrid-Thinking Free Model Timeouts & Retired Model IDs (`D-015`), NvidiaProvider, NvidiaRateLimiter, build_providers(), test_nvidia_rate_limiter_delays_calls_beyond_rpm_limit()

### Community 77 - "Code-Only Counting & Verified-Quote Rule"
Cohesion: 0.14
Nodes (14): 12-Interview Benchmark Success Metric (>=70% Measured Time Reduction), Code-Only Counting & Verified-Quote Rule, HETIC Judging Criteria Mapping (Time Saved, Human Judgment, Agent Design, Frugality, UX, Responsible AI), T4 Deterministic Substring Quote Verification & Scrubbed Offsets, Concurrency Cap (3) & Free-Quota Assumptions, D-012: Synthetic Data Only for Public Demo, HETIC AI Agents for Founders Challenge 2026, VeriSynth Product Concept (+6 more)

### Community 78 - "types.ts"
Cohesion: 0.06
Nodes (30): AuditActionType, BriefApprovedTheme, BriefContradictionsAndWeakSignals, BriefHypothesisAudit, BriefMethodNote, BriefMethodThresholds, BriefModelUsage, BriefQuote (+22 more)

### Community 79 - "scripts"
Cohesion: 0.25
Nodes (8): scripts, build, dev, format, lint, start, test:e2e, typecheck

### Community 80 - "F5-F7 Extraction, Verification & Clustering Specs"
Cohesion: 0.33
Nodes (6): FastAPI (Python 3.11) + Pydantic, F5-F7 Extraction, Verification & Clustering Specs, F5: Claim Extraction, F6: Deterministic Verification, F7: Theme Clustering, LLM JSON Output Validation (Pydantic)

### Community 81 - "ApiDomainError"
Cohesion: 0.07
Nodes (15): start_benchmark_demo(), _client_ip(), get_container(), rate_limit(), _dependency(), create_run(), CreateRunRequest, generate_run_token() (+7 more)

### Community 83 - "new/page.tsx"
Cohesion: 0.14
Nodes (30): NewRunPage(), handleAddName(), handleAddPaste(), parseFileToDraft(), getHealth(), LocalDraftInterview, ALLOWED_AUDIO_EXTENSIONS, ALLOWED_EXTENSIONS (+22 more)

### Community 84 - "pipeline/brief.py"
Cohesion: 0.05
Nodes (36): Challenges We Ran Into, Current Status & What's Next, How We Built It, Inspiration, VeriSynth — Devpost Project Page, What It Does, BriefNarrativeSection, BriefSingleSectionResponse (+28 more)

### Community 86 - "Settings"
Cohesion: 0.09
Nodes (17): get_connection(), create_app(), lifespan(), _purge_loop(), SlidingWindowRateLimiter, api_env(), _create_ready_5_run(), _mock_router_factory() (+9 more)

### Community 87 - "Paper Trail UI Components"
Cohesion: 0.18
Nodes (11): Frontend Layout (src/frontend/), Key & Browser Security Boundaries, Next.js (App Router) + TypeScript + Tailwind, Accessibility, Motion & Editorial Voice, Paper Trail Color Tokens (tokens.css), Paper Trail UI Components, Design System — Paper Trail, Typography, Spacing & Radius Scale (+3 more)

### Community 88 - "Settings"
Cohesion: 0.11
Nodes (11): Settings, ClusterThemesResponse, build_cluster_claim_payload(), build_cluster_user_prompt(), ClusterStageResult, load_cluster_prompt(), _normalize_theme_description(), _normalize_theme_title() (+3 more)

### Community 90 - "run_audit_stage"
Cohesion: 0.11
Nodes (11): get_review_payload(), count_ready_interviews(), count_theme_participants(), list_claims_for_active_themes(), list_rejection_reasons(), list_themes(), list_unlabeled_ready_participants(), list_unverified_claims() (+3 more)

### Community 92 - "VeriSynth — Detailed Presentation Plan & Storyboard"
Cohesion: 0.08
Nodes (24): 10. Source-of-Truth References Inside This Repo, 12-Interview Synthetic Benchmark Pack (`tests/fixtures/`), 1. One-Line Pitch & Core Thesis, 2. Why We Built It, 3. For Whom We Built It (Personas & Scope Boundaries), 4. The Problem It Solves (Problem → Mechanism Mapping), 5. What We Built (Architecture, Stack & Benchmark), 6. The UI — "Paper Trail" Design System & Screens (`S1`–`S7`) (+16 more)

### Community 93 - "compilerOptions"
Cohesion: 0.11
Nodes (18): compilerOptions, allowJs, esModuleInterop, incremental, isolatedModules, jsx, lib, module (+10 more)

### Community 94 - "audit/page.tsx"
Cohesion: 0.10
Nodes (37): Screen-by-Screen Walkthrough (Screenshots in `src/frontend/test-results/`), swr, ACTION_BADGE_MAP, asNum(), asStr(), AuditLogContent(), AuditLogPage(), AuditSkeleton() (+29 more)

### Community 95 - "Groq (Free Tier Fallback LLM & Optional Whisper)"
Cohesion: 0.50
Nodes (5): Groq (Free Tier Fallback LLM & Optional Whisper), Free-Tier Quota & Concurrency Drivers, K9 No Audio Speaker Diarization, Free-Quota Abuse & DoS Rate Limiting, VALIDATION_RULES.md Reference

### Community 97 - "PipelineWorker"
Cohesion: 0.19
Nodes (3): PipelineResult, PipelineWorker, test_in_process_worker_enforces_max_3_concurrent_runs()

### Community 98 - "eslint.config.mjs"
Cohesion: 0.25
Nodes (4): compat, __dirname, eslintConfig, __filename

### Community 99 - "layout.tsx"
Cohesion: 0.29
Nodes (4): inter, jetBrainsMono, metadata, sourceSerif4

### Community 100 - "Recovery Scenarios Playbook"
Cohesion: 0.33
Nodes (6): Recovery Scenarios Playbook, Dec 15 Scratch Redeploy Drill, Free-Tier Docker Backend Host (HF Space or Render), Decision D-005 (Backend Host Selection), Vercel Free Frontend (Next.js), Daily Triage & Dec 15 Feature Freeze

### Community 101 - "interviews.py"
Cohesion: 0.14
Nodes (5): add_interview(), delete_interview(), _next_participant_id(), _source_type_from_filename(), check_audio_minutes_cap()

### Community 102 - "router.py"
Cohesion: 0.09
Nodes (8): ProviderError, RouterMeta, OpenRouterProvider, _format_provider_error(), get_logger(), log_structured(), redact_secrets(), short_run_hash()

### Community 103 - "get_brief"
Cohesion: 0.13
Nodes (5): get_brief(), get_usage(), delete_run(), retry_run(), start_run()

### Community 104 - "/health Endpoint"
Cohesion: 0.33
Nodes (6): Deployment Failure Handling, Keep-Alive & Judging Window (Dec 18 - Jan 8, 2027), Deployment Smoke Flow, /health Endpoint, Manual Monitoring Checklist (Free Tier), Operations Readiness Gate

### Community 105 - "Task Skill Orchestrator"
Cohesion: 0.50
Nodes (3): Automatic Routing Table, Resolution Protocol, Task Skill Orchestrator

### Community 108 - "tailwindcss"
Cohesion: 0.50
Nodes (3): tailwindcss, tailwindcss@^3.4.17, config

### Community 111 - "MEMORY.md"
Cohesion: 0.50
Nodes (3): After every task or code change, Before starting, MEMORY.md

### Community 113 - "ingest.py"
Cohesion: 0.13
Nodes (12): _classify_role(), compute_content_hash(), decode_text_bytes(), find_duplicate_participant(), ingest_interview(), IngestedInterview, IngestError, _is_binary_bytes() (+4 more)

### Community 115 - "dependencies"
Cohesion: 0.29
Nodes (7): react-dom, dependencies, lucide-react@^0.475.0, next@^15.5.0, react@^19.0.0, react-dom@^19.0.0, swr@^2.3.3

### Community 118 - "list_run_events"
Cohesion: 0.22
Nodes (5): get_run_status(), count_claims_by_verification(), get_latest_run_provider(), list_run_events(), test_brief_fabricated_quote_and_wrong_number_rejected_regen_and_fallback()

### Community 119 - ".db_lock"
Cohesion: 0.25
Nodes (5): 1. Data Categories & Synthetic Demo Policy, 2. Privacy & Security Controls (Verified in Code), 3. Known Limitations, Bias & Honest Mitigations (`KNOWN_ISSUES.md` `K1`–`K12`), 4. Real Failure Cases Observed During Testing & Hardening, Responsible AI, Privacy, Limits & Observed Failure Cases

### Community 122 - "submission_checklist.md"
Cohesion: 0.50
Nodes (3): 1. Local Code & Verification Status (Observed), 2. Open Human / Live-Host Actions Before Submission, Devpost Submission & Release Checklist

### Community 123 - "Demo Guide and Devpost Submission"
Cohesion: 0.25
Nodes (9): Demo Guide and Devpost Submission, INTEGRATION_SPEC.md Reference, Observability Specification, Performance Budget, TRD.md Reference, Delivery Readiness Gate, Acceptance Criteria, FEATURE_SPECIFICATIONS.md Reference (+1 more)

### Community 124 - "themes Table"
Cohesion: 0.50
Nodes (5): Stage 6: Cluster Themes, Stage 4: Extract Claims, theme_claims Table, themes Table, Scoped LLM Context Assembly

### Community 127 - "1. Separation of Responsibilities"
Cohesion: 0.50
Nodes (4): 1. Separation of Responsibilities, 2. How the Review Gate Is Enforced (Not Advisory), Human Judgment & Enforced Review Gate, Why Human Judgment Matters Here

## Ambiguous Edges - Review These
- `Transcript Ingest, Deduplication, and Speaker Label Parsing` → `Custom VTT Parser and Rate Limiter Preference`  [AMBIGUOUS]
  docs/development/agent-prompts/T-011-012_ingest_and_scrub.md · relation: conceptually_related_to
- `Next.js App Router Foundation, Design Tokens, and UI Primitives` → `Approved Frontend Packages (Next.js, React, Tailwind, Playwright)`  [AMBIGUOUS]
  docs/development/DEPENDENCIES.md · relation: conceptually_related_to
- `Constant-Time Run Token Auth, Optimistic Locking, Idempotency, and Transactional Decisions` → `Custom VTT Parser and Rate Limiter Preference`  [AMBIGUOUS]
  docs/development/agent-prompts/T-021_review_apis.md · relation: conceptually_related_to
- `Free-Tier Docker Backend Host (HF Space or Render)` → `Keep-Alive & Judging Window (Dec 18 - Jan 8, 2027)`  [AMBIGUOUS]
  docs/operations/DEPLOYMENT.md · relation: conceptually_related_to
- `Ollama (Local Open-Weight Offline Fallback)` → `Live-Provider Smoke Script (Dec 1, 12, 16)`  [AMBIGUOUS]
  docs/quality/TESTING_STRATEGY.md · relation: conceptually_related_to
- `T-010 SQLite Persistence & Code-Only Counting Implementation` → `docs/README.md (48-File Documentation Index)`  [AMBIGUOUS]
  docs/README.md · relation: conceptually_related_to
- `Frontend Layout (src/frontend/)` → `Client State, Optimistic Overlay & Undo Buffer`  [AMBIGUOUS]
  docs/design/STATE_MANAGEMENT.md · relation: implements
- `docs/README.md (48-File Documentation Index)` → `README.md (Root Placeholder)`  [AMBIGUOUS]
  README.md · relation: semantically_similar_to

## Knowledge Gaps
- **112 isolated node(s):** `verisynth`, `Universal Session Starter, End-of-Task Verification, and Human Review`, `Structured Logging and API Error Shape Standards`, `python-multipart`, `Vercel Free Frontend (Next.js)` (+107 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 740 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **45 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `useColdStartNotice()` connect `app/page.tsx` to `new/page.tsx`, `VeriSynth — Detailed Presentation Plan & Storyboard`, `audit/page.tsx`, `.db_lock`?**
  _High betweenness centrality (0.082) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `ProviderRouter` (e.g. with `Settings` and `run_cluster_stage()`) actually correct?**
  _`ProviderRouter` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `verisynth`, `Universal Session Starter, End-of-Task Verification, and Human Review`, `Structured Logging and API Error Shape Standards` to the rest of the system?**
  _112 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Sequential Agent Prompt Execution Order` be split into smaller, more focused modules?**
  _Cohesion score 0.05516431924882629 - nodes in this community are weakly interconnected._
- **Why does `Environment Variables and Setup` connect `Sequential Agent Prompt Execution Order` to `DECISIONS.md (Architecture & Project Decisions)`?**
  _High betweenness centrality (0.071) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Transcript Ingest, Deduplication, and Speaker Label Parsing` and `Custom VTT Parser and Rate Limiter Preference`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Next.js App Router Foundation, Design Tokens, and UI Primitives` and `Approved Frontend Packages (Next.js, React, Tailwind, Playwright)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._