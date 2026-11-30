# CHANGELOG
Format: date — change — files. Newest first.

## 2026-11-30
- T-015: Implemented deterministic quote verification stage in `src/backend/pipeline/verify.py` (`verify_claim`, `count_words`, `run_verify_stage`) and 13 unit/fixture/DB tests in `tests/backend/test_verify.py` covering offsets, planted fakes, paraphrases, wrong speaker, cross-turn quotes, Unicode/case/whitespace normalization, cross-participant rejection, 5–60 word bounds, and DB updates (40/40 tests passing).
- T-014: Implemented `src/backend/llm/prompts/extract.md`, `src/backend/pipeline/extract.py`, `list_turns` / `delete_claims_for_run` in `src/backend/db/repositories.py`, and 3 `MockProvider` unit tests in `tests/backend/test_extract.py` (27/27 tests passing).
- T-016: Added 12-interview synthetic B2B benchmark fixtures (`tests/fixtures/hypotheses.json`, `benchmark/P01.txt..P12.txt`), plan-authored ground truth (`expected_counts.json`), and validator (`check_fixtures.py`); all quotes, counts, `too_short`, polite false signals, and PII scans pass.
- T-013 (+ NVIDIA NIM): Implemented `src/backend/config.py`, `src/backend/util/logging.py`, `src/backend/llm/` (`base.py`, `schemas.py`, `gemini.py`, `groq.py`, `nvidia.py`, `openrouter.py`, `ollama.py`, `router.py`), and 8 mocked `respx` tests in `tests/backend/test_router.py`; updated `INTEGRATION_SPEC.md`, `DEMO_GUIDE.md`, `OBSERVABILITY.md`, `DECISIONS.md` (`D-004`), and `TASK_TRACKER.md` (`T-013` ☑).
- Added NVIDIA NIM environment variables (`NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `MODEL_NVIDIA`, `NVIDIA_RPM_LIMIT`) to `.env.example` (names only), local `.env`, `docs/development/ENVIRONMENT.md`, and `docs/project-management/DECISIONS.md` (`D-014`).
- T-011/T-012: Implemented `src/backend/util/normalize.py`, `src/backend/util/chunking.py`, `src/backend/pipeline/scrub.py`, `src/backend/pipeline/ingest.py`, and 8 unit tests in `tests/backend/test_scrub.py` (all 16 backend tests pass).
- Built VeriSynth knowledge graph in `graphify-out/` (`GRAPH_REPORT.md`, `graph.json`, `graph.html`, `manifest.json`, `cost.json`) across 77 project files (527 nodes, 861 edges, 42 communities) with `.graphifyignore` excluding `.agents/skills/`.

## 2026-11-29
- Fixed `scripts/check.sh` secret hygiene scan to exclude git-ignored `.env`/`.env.*` files and print filenames only (`-l`), preventing local key leakage.
- Added mandatory `gravitas` pre-task rule in `.agents/rules/gravitas.md` (`trigger: always_on`), `AGENTS.md`, and `docs/development/agent-prompts/00_START_HERE.md`.
- T-010: Implemented `src/backend/db/schema.sql`, `connection.py` (WAL, FK ON, 5s busy timeout, atomic transactions), `repositories.py` (parameterized queries, SQL participant counting, pure hypothesis verdict rules, append-only decisions, optimistic versioning, TTL purge/cascade delete), and 8 unit tests in `tests/backend/test_counts.py`.
- T-002: Added `.gitignore`, `.env.example`, `pyproject.toml`, `requirements.txt`, `scripts/check.sh`, pinned approved Python backend dependencies in `docs/development/DEPENDENCIES.md`, and verified lint/format/secret-scan checks in `.venv` (Python 3.12.15).
- Refined commit/push workflow across `AGENTS.md`, `00_START_HERE.md`, `CONTRIBUTING.md`, `IMPLEMENTATION_PLAN.md`, `ACCEPTANCE_CRITERIA.md`, and `MEMORY.md`: require granular per-unit commits (no `git add .`) and ask the user before pushing to GitHub.
- Added post-task GitHub push rule across `AGENTS.md`, `00_START_HERE.md`, `CONTRIBUTING.md`, `IMPLEMENTATION_PLAN.md`, `ACCEPTANCE_CRITERIA.md`, and `MEMORY.md`.
- Added `MEMORY.md` and updated `AGENTS.md`, `00_START_HERE.md`, `CONTRIBUTING.md`, `PROJECT_STRUCTURE.md`, `IMPLEMENTATION_PLAN.md`, `ACCEPTANCE_CRITERIA.md`, and `README.md` to require a post-task entry (what, why, how, timestamp, verification) after every task.
- Added `docs/development/agent-prompts/` (17 copy-paste task prompts + universal starter/verification prompts).
- Initial documentation set (47 files) created. No application code yet.
