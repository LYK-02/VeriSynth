# T-020 — Theme clustering, recount, hypothesis audit wiring
```
Read AGENTS.md, docs/design/FEATURE_WHY_WHAT_HOW.md (F7, F9), docs/architecture/DATA_FLOW.md (stages 6-7), docs/design/VALIDATION_RULES.md, docs/architecture/DATABASE_SCHEMA.md.
Task: implement src/backend/pipeline/cluster.py, audit.py (hypotheses) and llm/prompts/cluster.md, plus pipeline/runner.py that runs all stages in order and persists run state after each stage (ingest, scrub, [transcribe], extract, verify, cluster -> awaiting_review), resumable on retry, one in-process worker, max 3 concurrent runs.
Cluster: input is verified claims as (claim_id, type, summary, participant_id) ONLY: no counts, no raw transcripts. Output theme -> claim_ids. Code drops unknown claim ids, puts orphans in an "Unthemed" theme, ensures each verified claim is in exactly one active theme, then counts come from repositories (SQL). The LLM must never output a count or verdict.
Tests with MockProvider + tests/fixtures: pipeline reaches awaiting_review; hallucinated claim id dropped; every verified claim in exactly one theme; interrupted run resumes at the failed stage; counts equal expected_counts.json when the mock extractor returns the planted claims.
Run pytest, show output.
```
