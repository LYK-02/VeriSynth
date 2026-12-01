# INTEGRATION SPEC — Model providers

Related: `TECH_STACK.md`, `ERROR_HANDLING.md`, `OBSERVABILITY.md`, `ENVIRONMENT.md`.

## Provider router (`src/backend/llm/router.py`)
Interface: `complete_json(stage, system, user, schema) -> (parsed, meta)` and `transcribe(audio_path) -> text`.
Order for text stages: Gemini → Groq → NVIDIA → OpenRouter `:free` → Ollama (only if `OLLAMA_BASE_URL` reachable). Skip providers with no key.

| Event | Behavior |
|---|---|
| HTTP 429 | Mark provider "cooling" for `Retry-After` (default 60 s); try next provider immediately |
| HTTP 5xx / timeout (90 s) | One retry with 1 s backoff, then next provider |
| Invalid JSON / schema fail | Retry same provider up to 2 times with "return valid JSON only" repair prompt; then next provider |
| All providers fail | Stage → `failed_retryable`; UI shows Retry |
| Token bucket (Groq) | Pre-call estimate; sleep to stay under configured TPM (`GROQ_TPM_LIMIT`, default 6000 for headroom) |
| RPM limiter (NVIDIA) | Sliding 60 s limiter under `NVIDIA_RPM_LIMIT` (default 30 for headroom under ~40 RPM free limit) |

## Per-provider notes
- **Gemini (AI Studio, free):** free-tier inputs may be used to improve Google products → consent notice mandatory before any run that may call Gemini. Search grounding is not used.
- **Groq:** low token-per-minute limits → chunk ≤ 2,500 tokens; Whisper limits on audio seconds/hour and file size → enforce `MAX_AUDIO_MINUTES_PER_RUN`. Verify limits in console; retired models must not be referenced.
- **NVIDIA NIM (`build.nvidia.com`):** free tier, open-weight Nemotron (`MODEL_NVIDIA`, OpenAI-compatible `/chat/completions`, no provider-specific JSON mode), ~40 RPM per model, intended for development/prototyping; one shared key means judges share the quota (`D-014`). `NvidiaProvider` automatically sends `chat_template_kwargs: {"enable_thinking": false}` for `nvidia/nemotron-3*` hybrid reasoning models (`nvidia/nemotron-3.5-lightning-30b-a3b` verified via `/v1/models` on 2026-12-01) and limits concurrent extraction workers (`MAX_EXTRACT_WORKERS = 4`) behind `NvidiaRateLimiter`.
- **OpenRouter `:free`:** rotating models, low daily cap → fallback only.
- **Ollama:** optional local fallback for offline demo; model chosen by env.

## Logging contract
Each call writes `llm_usage` (provider, model, tokens, latency, ok) and a `run_events` line. Never log prompts or completions.

## Prompts
Stored in `src/backend/llm/prompts/*.md`, versioned in git. Prompts must: forbid counting, forbid paraphrased quotes ("copy verbatim"), require `participant_id` from provided labels only, and output only JSON per schema.

## Adding a provider
Implement `base.Provider`, add to router order via env, add a unit test with a mocked 429, update this file and `DEPENDENCIES.md`.
