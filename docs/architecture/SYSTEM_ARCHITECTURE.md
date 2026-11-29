# SYSTEM ARCHITECTURE

Related: `DATA_FLOW.md`, `API_SPECIFICATION.md`, `DATABASE_SCHEMA.md`, `INTEGRATION_SPEC.md`, `TECH_STACK.md`.

## Components
```mermaid
flowchart LR
  U[Founder browser<br/>Next.js UI] -->|REST + run token| API[FastAPI backend]
  API --> DB[(SQLite)]
  API --> PIPE[Pipeline worker<br/>in-process thread]
  PIPE --> SCRUB[PII scrubber - local]
  PIPE --> VER[Deterministic verifier - local]
  PIPE --> LLM[Provider router]
  LLM --> G[Gemini free tier]
  LLM --> Q[Groq free tier]
  LLM --> O[OpenRouter :free]
  LLM --> L[Ollama local - optional]
  PIPE --> W[Groq Whisper]
```
(Export this diagram to PNG via Excalidraw/Mermaid for the Devpost architecture-diagram requirement.)

## Principles
1. **LLMs propose, code disposes.** Models extract and cluster; code verifies quotes, counts, verdicts.
2. **Human gate is a state, not a suggestion.** Run state `awaiting_review` blocks brief generation server-side.
3. **Local before remote.** PII scrub and verification never leave the server.
4. **Provider-agnostic.** All model calls go through one router (`INTEGRATION_SPEC.md`).
5. **Small and boring.** One process, one SQLite file, polling for progress.

## Run state machine
`created → ingesting → scrubbing → transcribing → extracting → verifying → clustering → awaiting_review → locked → generating_brief → complete`
Side states: `failed_retryable`, `failed_final`, `expired`, `deleted`. Transitions only forward except retry of the failed stage. See `STATE_MANAGEMENT.md`.

## Boundaries
- Frontend never calls model providers and never holds API keys.
- Backend holds keys in env only (`ENVIRONMENT.md`).
- Browser stores only run id + token (sessionStorage) and UI state.

## Scaling note
Not designed for scale; designed for correctness at ≤ 25 interviews/run and a few concurrent judge runs. Concurrency cap: 3 active pipelines (queue others) to protect free-tier rate limits.
