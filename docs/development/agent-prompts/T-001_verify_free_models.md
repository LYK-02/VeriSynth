# T-001 — Verify free models and limits (HUMAN first, agent second)

**Human steps (agent cannot do these):** open Google AI Studio, Groq console, OpenRouter, (Ollama if used). For each, note: exact model ids available on the free tier today, rate limits (RPM/RPD/TPM), context size, JSON-mode support, Whisper limits (audio seconds/file size), and data-use terms for free tier. Take dated screenshots into `docs/delivery/evidence/`.

**Then paste to the agent:**
```
Read AGENTS.md, docs/architecture/TECH_STACK.md, docs/architecture/INTEGRATION_SPEC.md, docs/development/ENVIRONMENT.md.
Here are the verified provider facts (from the consoles, dated today): <PASTE YOUR NOTES>.
Task: update docs/project-management/DECISIONS.md (close D-007 with the verified model ids and limits, with date), update .env.example values/comments and ENVIRONMENT.md defaults (GROQ_TPM_LIMIT, MAX_AUDIO_MINUTES_PER_RUN), and fix any statement in the docs that contradicts these facts. Do not write application code. List every doc you changed.
```
