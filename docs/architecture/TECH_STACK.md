# TECH STACK

Related: `DEPENDENCIES.md`, `DECISIONS.md` (D-001…D-004), `INTEGRATION_SPEC.md`.

| Layer | Choice | Why | Alternative rejected |
|---|---|---|---|
| Frontend | Next.js (App Router) + TypeScript + Tailwind | Team knows React/TS; fast UI for review screen | Streamlit (weaker custom UX, harder to match design system) |
| Backend | FastAPI (Python 3.11) + Pydantic | Pydantic schema validation of LLM JSON; Python for verifier | Node (less convenient for text processing) |
| DB | SQLite | Zero cost, single file, enough for TTL runs | Postgres/Supabase (extra setup, no benefit) |
| Orchestration | Plain Python stage functions + persisted run state | The "pause" is a DB state; fewer moving parts | LangGraph (see D-003; revisit only if time remains) |
| Transcription | Groq Whisper (`whisper-large-v3-turbo`) | Free tier; fast | Local Whisper (heavy for free hosts) |
| Extraction/clustering | Gemini free tier primary; Groq open-weight, OpenRouter `:free`, Ollama fallbacks | Free, JSON-capable, failover | Any paid API (forbidden) |
| Hosting | Frontend: Vercel free. Backend: Hugging Face Spaces (Docker) or Render free (D-005) | $0 | — |
| Diagrams | Mermaid → Excalidraw export | Required by hackathon | — |

## Model names
Model identifiers change often. **Do not hard-code.** Read from env (`ENVIRONMENT.md`). Before build, a teammate verifies in each console which models are currently free and records them in `DECISIONS.md` (D-007). Report-suggested names (e.g., Gemini "3.x Flash" variants, Groq `openai/gpt-oss-*`) are **unverified**.

## Hard rules
- No paid API at runtime. No new dependency without a line in `DEPENDENCIES.md`.
- No vector DB, ORM migrations framework, or message queue in MVP.
