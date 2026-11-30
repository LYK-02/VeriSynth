# OBSERVABILITY

Related: `../quality/ERROR_HANDLING.md`, `../architecture/INTEGRATION_SPEC.md`, `PERFORMANCE_BUDGET.md`.

## Logging
Structured JSON to stdout: `ts, level, run_id (short hash), stage, event, provider, model, latency_ms, ok, error_code`. **Never** transcripts, prompts, completions, tokens or user text.

## In-app diagnostics
- `run_events` (shown in S3 collapsed log).
- `llm_usage` → `GET /runs/{id}/usage`: calls, prompt/completion tokens per provider/stage → used to fill the AI Disclosure Statement ("estimate of tokens or calls per run").
- `/health`: `{status, providers:{gemini:bool, groq:bool, nvidia:bool, openrouter:bool, ollama:bool}, version}` (booleans only).

## Metrics to watch during judging
Pipeline failures by stage, provider failover count, p95 stage latency, purge count.

## Alerts
None automated (free tier). Manual check at: Dec 15, 17, 18, and every few days until Jan 8. Checklist: `/health` OK, benchmark run passes, quotas not exhausted.

## Debug procedure
1. Get run short id from user/log. 2. Read `run_events` for the run. 3. Reproduce with the fixture. 4. Add regression test.
