# DEPLOYMENT (free tier only)

Related: `../development/ENVIRONMENT.md`, `PRODUCTION_READINESS.md`, `BACKUP_RECOVERY.md`, `../project-management/DECISIONS.md` (D-005).

## Targets
| Part | Host | Notes |
|---|---|---|
| Frontend | Vercel free (Next.js) | env `NEXT_PUBLIC_API_BASE` |
| Backend | Hugging Face Space (Docker) **or** Render free web service (decide D-005 by Dec 9) | verify RAM, cold start, sleep policy, outbound HTTPS, secret storage before choosing |
| Repo | GitHub public | MIT or Apache-2.0 license; no secrets |

## Steps (target flow)
1. Backend: `Dockerfile` (python slim, install requirements, run uvicorn on `$PORT`). Set secrets in host settings (never in image). Set `ALLOWED_ORIGINS` to the frontend URL.
2. Frontend: connect repo to Vercel; set `NEXT_PUBLIC_API_BASE`.
3. Smoke: `/api/health` → 200; run benchmark; check `/usage`.
4. Keep-alive: if host sleeps, add a manual warm-up step before recording/judging windows (Dec 18–Jan 8: judges may test; consider an uptime ping that is allowed by host policy — verify before relying on it).
5. Judging window: leave the app up through Jan 8, 2027; document the test link and "Load benchmark" button in Devpost.

## Environments
local (`.env`) · production (host secrets). No staging in MVP.

## Rollback
Redeploy previous commit (host UI or `git revert`). DB is ephemeral by design.

## Deployment failure handling
Build fails → fix on branch, do not edit prod by hand. Provider key wrong → `/health` shows provider flags false. CORS errors → check `ALLOWED_ORIGINS`.
