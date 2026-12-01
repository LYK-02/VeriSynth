# VeriSynth

**Interview synthesis you can verify.**

VeriSynth turns customer-discovery transcripts into a quote-verified evidence matrix, a hypothesis audit, and a founder-locked decision brief using only free-tier/open-weight LLMs.

- **LLMs propose, code disposes:** participant counts come strictly from SQL over unique ready interviewees (`>= 150` words), and quotes appear only when deterministically verified against scrubbed interviewee text (`claims.verified = 1`).
- **Mandatory Review Gate:** brief generation (`GET /api/runs/{id}/brief`) is server-blocked (`NOT_LOCKED`) until a human approves, merges, splits, or rejects every proposed theme (`POST /api/runs/{id}/lock`), writing an append-only `decisions` audit row per action.
- **Privacy by design:** local PII scrubbing runs before any network call; runs have 128-bit hashed capability tokens, no cross-run memory, and a 24-hour TTL purge (`DELETE /api/runs/{id}` or automatic cleanup).

---

## Repository layout

- `src/backend/` — FastAPI app, SQLite WAL repositories, local PII scrubber, deterministic verifier, provider failover router (`Gemini -> Groq -> NVIDIA NIM -> OpenRouter -> Ollama`), pipeline runner, and brief generator.
- `src/frontend/` — Next.js 15 + Tailwind CSS + SWR UI (`Paper Trail` light theme).
- `tests/fixtures/` — 12-interview synthetic benchmark pack (`P01..P12`, `hypotheses.json`, `expected_counts.json`).
- `tests/backend/` & `tests/e2e/` — pytest backend suite and Playwright + Axe E2E suite.
- `docs/` — source-of-truth specifications (`docs/README.md`).

---

## Local setup

### 1. Configure environment

```bash
cp .env.example .env
```

Fill at least one free-tier provider key (or `OLLAMA_BASE_URL`) and verified model IDs in `.env`. Never commit `.env`. See [`docs/development/ENVIRONMENT.md`](docs/development/ENVIRONMENT.md) for all variable names.

### 2. Run backend (Python 3.12+)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.backend.main:app --reload --port 8000
```

Or run the backend container locally via Docker Compose:

```bash
docker compose up --build
```

Verify liveness:

```bash
curl -s http://127.0.0.1:8000/api/health
```

### 3. Run frontend (Node 22+)

```bash
cd src/frontend
npm ci
npm run dev
```

Open `http://localhost:3000`.

### 4. Run checks

```bash
./scripts/check.sh
npm --prefix src/frontend run typecheck
npm --prefix src/frontend run lint
npm --prefix src/frontend run build
npm --prefix src/frontend run test:e2e
```

---

## Deploy (free hosts)

Architecture target: **Backend in Docker (Render free Web Service or Hugging Face Space)** + **Frontend on Vercel (Hobby free tier)**. Never bake `.env` or API keys into images or commits.

### Option A: Backend on Render (Docker Web Service)

1. Connect this GitHub repo in Render → **New + → Web Service** (Runtime: **Docker**, Instance Type: **Free**).
2. Leave Docker build context at repo root (`Dockerfile` runs as non-root `appuser` and binds `$PORT` automatically).
3. Set **Health Check Path** to `/api/health`.
4. Add environment variables in the Render dashboard (**Environment** tab):
   - At least one provider key + model IDs (`GEMINI_API_KEY`, `MODEL_EXTRACT_PRIMARY`, `MODEL_CLUSTER_PRIMARY`, `GROQ_API_KEY`, `MODEL_EXTRACT_FALLBACK_GROQ`, `NVIDIA_API_KEY`, `MODEL_NVIDIA`, `OPENROUTER_API_KEY`, `MODEL_FALLBACK_OPENROUTER`).
   - `DATABASE_URL=/app/data/verisynth.db` (ephemeral local disk on free tier; TTL cleanup runs on startup and every 30 min).
   - `ALLOWED_ORIGINS=https://<your-vercel-domain>` (comma-separated, no trailing slash).
5. Deploy and verify `GET https://<your-render-url>/api/health` returns `200` with expected `"providers"` booleans.

### Option B: Backend on Hugging Face Spaces (Docker)

1. Create a Docker Space on Hugging Face and push the repo (or sync via Space Git remote).
2. Set `PORT=7860` (or `app_port: 8000` in Space metadata) and configure the same provider secrets + `ALLOWED_ORIGINS` in **Settings → Variables and secrets**.
3. Verify `GET https://<your-space-url>/api/health` returns `200`.

### Frontend on Vercel

1. Import the GitHub repo in Vercel → set **Root Directory** to `src/frontend` (Framework Preset: **Next.js**).
2. Add environment variable:
   - `NEXT_PUBLIC_API_BASE=https://<your-backend-url>` (no trailing slash; public URL only, no secrets).
3. Deploy, copy your final `https://<your-vercel-domain>` URL, and add it to `ALLOWED_ORIGINS` on the backend host (then redeploy/restart the backend so CORS updates).

### Post-deploy smoke checks (fresh incognito browser)

1. Open `https://<your-backend-url>/api/health` → `200`, booleans only.
2. Open `https://<your-vercel-domain>` → click **Try the 12-interview benchmark**.
3. Confirm cold-start notice appears if the backend wakes for > 5 s, run reaches Review Gate (`awaiting_review`), complete decisions → lock → brief `.md`/`.json` downloads → delete run.
4. Confirm zero API keys appear in browser Network tab, logs, or repo history.
