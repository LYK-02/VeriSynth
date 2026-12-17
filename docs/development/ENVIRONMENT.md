# ENVIRONMENT

Related: `../../.env.example`, `../operations/DEPLOYMENT.md`, `../quality/SECURITY.md`.

## Variables
| Name | Required | Meaning |
|---|---|---|
| GEMINI_API_KEY | recommended | Google AI Studio free key |
| GROQ_API_KEY | recommended | Groq free key (LLM + Whisper) |
| OPENROUTER_API_KEY | optional | fallback |
| NVIDIA_API_KEY | optional | NVIDIA NIM free key (`build.nvidia.com`) |
| NVIDIA_BASE_URL | optional | default `https://integrate.api.nvidia.com/v1` |
| OLLAMA_BASE_URL | optional | local fallback endpoint |
| MODEL_EXTRACT_PRIMARY / MODEL_CLUSTER_PRIMARY | required if Gemini key set | verified model ids for Gemini (startup + `/api/health` require a model alongside any API key) |
| MODEL_EXTRACT_FALLBACK_GROQ / MODEL_FALLBACK_OPENROUTER / MODEL_FALLBACK_OLLAMA | required if provider key/url set | fallback model ids |
| MODEL_NVIDIA | required if `NVIDIA_API_KEY` set | verified NVIDIA NIM model id |
| MODEL_TRANSCRIBE_GROQ | if audio | Whisper model id |
| GROQ_TPM_LIMIT | optional | default 6000 |
| NVIDIA_RPM_LIMIT | optional | default 30 (free tier ~40 RPM/model; verify in console) |
| RUN_TTL_HOURS | optional | default 24 |
| MAX_INTERVIEWS, MAX_AUDIO_MINUTES_PER_RUN | optional | defaults 25 / 60 |
| ALLOWED_ORIGINS | yes | CORS allow-list (frontend URL) |
| DATABASE_URL | optional | default local sqlite file |
| NEXT_PUBLIC_API_BASE | frontend | backend URL (public, no secrets) |

## Rules
- Startup validation fails fast if **no** LLM provider key/endpoint is configured.
- `.env` is git-ignored; hosts use their secret managers; **no key may appear in the repo, video, logs or workflow export** (hackathon rule).
- Different keys for local vs deployed; rotate any key that was ever pasted into chat/screenshots.

## Local setup (target)
1. `cp .env.example .env` and fill keys. 2. Backend: create venv, install, `uvicorn src.backend.main:app --reload`. 3. Frontend: `npm install`, `npm run dev`. 4. `pytest` and `npm run test:e2e`.
