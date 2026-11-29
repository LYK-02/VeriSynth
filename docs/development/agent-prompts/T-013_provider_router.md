# T-013 — Provider router with failover
```
Read AGENTS.md, docs/architecture/INTEGRATION_SPEC.md, docs/quality/ERROR_HANDLING.md, docs/development/ENVIRONMENT.md, docs/operations/OBSERVABILITY.md.
Task: implement src/backend/llm/ (base.py, router.py, gemini.py, groq.py, openrouter.py, ollama.py, schemas.py) and config.py env validation.
- Interface: complete_json(stage, system, user, schema) -> (parsed, meta); transcribe(path) -> text.
- Order from env: Gemini -> Groq -> OpenRouter(:free) -> Ollama. Skip providers without key/endpoint. Fail fast at startup if none configured.
- 429: cooldown that provider (Retry-After, default 60s) and try next immediately. 5xx/timeout(30s): one retry with backoff then next. Invalid JSON/schema: up to 2 repair retries then next provider.
- Groq token bucket under GROQ_TPM_LIMIT.
- Model names ONLY from env. Never log prompts/completions. Write llm_usage + run_events via repositories.
- Provide a MockProvider for tests that returns fixture JSON.
Tests with respx: 429 on primary -> completes on fallback and logs the switch; invalid JSON repair; all providers fail -> raises PROVIDER_UNAVAILABLE; cooldown honored.
Do NOT call real APIs in tests. Run pytest and show output.
```
