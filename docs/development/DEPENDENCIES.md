# DEPENDENCIES (approved list)

Related: `TECH_STACK.md`, `../../AGENTS.md`. Add a row **before** installing anything new. Pin versions at install time (record the exact version you installed).

## Backend (Python)
| Package | Purpose | Pinned |
|---|---|---|
| fastapi, uvicorn | API server | `fastapi==0.165.0`, `uvicorn==0.55.0` |
| pydantic | validation of requests and LLM JSON | `pydantic==2.14.4` |
| httpx | provider HTTP calls (timeouts, retries) | `httpx==0.29.0` |
| python-multipart | file uploads | `python-multipart==0.0.34` |
| webvtt-py (or small custom parser) | VTT parsing — prefer custom to avoid a dependency | — |
| slowapi (or custom limiter) | rate limiting — prefer custom if < 40 lines | — |
| pytest, pytest-asyncio, respx | tests + HTTP mocking | `pytest==9.2.0`, `pytest-asyncio==1.5.0`, `respx==0.23.1` |
| ruff, black | lint/format | `ruff==0.17.6`, `black==26.10.1` |
(No ORM; use `sqlite3` stdlib. Runtime/test virtualenv verified on Python 3.12.15; pin list in `requirements.txt`.)

## Frontend
| Package | Purpose |
|---|---|
| next, react, react-dom, typescript | app |
| tailwindcss | styling mapped to tokens |
| swr **or** @tanstack/react-query (choose one, D-010) | server-state cache |
| lucide-react | icons |
| @playwright/test | e2e |
| eslint, prettier | lint/format |
Fonts via `next/font` (Source Serif 4, Inter, JetBrains Mono).

## Forbidden
Paid-API SDK requiring paid keys at runtime; analytics/tracking scripts; vector databases; any package without a license compatible with public repo release.
