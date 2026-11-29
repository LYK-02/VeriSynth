# DEPENDENCIES (approved list)

Related: `TECH_STACK.md`, `../../AGENTS.md`. Add a row **before** installing anything new. Pin versions at install time (record the exact version you installed).

## Backend (Python)
| Package | Purpose |
|---|---|
| fastapi, uvicorn | API server |
| pydantic | validation of requests and LLM JSON |
| httpx | provider HTTP calls (timeouts, retries) |
| python-multipart | file uploads |
| webvtt-py (or small custom parser) | VTT parsing — prefer custom to avoid a dependency |
| slowapi (or custom limiter) | rate limiting — prefer custom if < 40 lines |
| pytest, pytest-asyncio, respx | tests + HTTP mocking |
| ruff, black | lint/format |
(No ORM; use `sqlite3` stdlib.)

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
