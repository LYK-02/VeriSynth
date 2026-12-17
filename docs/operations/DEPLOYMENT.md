# DEPLOYMENT (free tier only)

Related: `../development/ENVIRONMENT.md`, `PRODUCTION_READINESS.md`, `BACKUP_RECOVERY.md`, `../project-management/DECISIONS.md` (D-005).

## Targets
| Part | Host | Notes |
|---|---|---|
| Frontend | Vercel free (Next.js) — live at `https://veri-synth-rolr.vercel.app/` | env `NEXT_PUBLIC_API_BASE` |
| Backend | Hugging Face Space (Docker) **or** Render free web service (decide D-005 by Dec 9) | verify RAM, cold start, sleep policy, outbound HTTPS, secret storage before choosing (`ALLOWED_ORIGINS=https://veri-synth-rolr.vercel.app`) |
| Repo | GitHub public | MIT or Apache-2.0 license; no secrets |

## Steps (target flow)
1. Backend: `Dockerfile` (python slim, install requirements, run uvicorn on `$PORT`). Set secrets **and** their matching `MODEL_*` env vars in host settings (never in image; e.g., `NVIDIA_API_KEY` + `MODEL_NVIDIA`, or `GEMINI_API_KEY` + `MODEL_EXTRACT_PRIMARY` / `MODEL_CLUSTER_PRIMARY`). Set `ALLOWED_ORIGINS=https://veri-synth-rolr.vercel.app`. Configuring multiple free-tier providers (`GEMINI_*`, `GROQ_*`, `NVIDIA_*`, `OPENROUTER_*`) is strongly recommended in case Render's shared outbound IP hits rate limits.
2. Frontend: connect repo to Vercel; set `NEXT_PUBLIC_API_BASE`.
3. Smoke: `/api/health` → 200; run benchmark; check `/usage`.
4. Keep-alive: if host sleeps, add a manual warm-up step before recording/judging windows (Dec 18–Jan 8: judges may test; consider an uptime ping that is allowed by host policy — verify before relying on it).
5. Judging window: leave the app up through Jan 8, 2027; document the test link and "Load benchmark" button in Devpost.

## Environments
local (`.env`) · production (host secrets). No staging in MVP.

## Rollback
Redeploy previous commit (host UI or `git revert`). DB is ephemeral by design.

## Deployment failure handling
Build fails → fix on branch, do not edit prod by hand. Provider key wrong or missing `MODEL_*` → `/api/health` shows provider flags `false` and startup logs `PROVIDER_UNAVAILABLE` with missing `MODEL_*` hint; `run_events` surfaces exact HTTP status (`401`/`404`/`429`). Rate-limit burst (`429`) → router pauses briefly (`<=15s`) or fails over; `Retry stage` clears cooldowns and resumes from the failed stage. CORS errors → check `ALLOWED_ORIGINS`.
