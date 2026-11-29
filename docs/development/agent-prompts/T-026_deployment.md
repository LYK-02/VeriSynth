# T-026 — Deploy to free hosts
```
Read AGENTS.md, docs/operations/DEPLOYMENT.md, docs/development/ENVIRONMENT.md, docs/quality/SECURITY.md, docs/operations/PRODUCTION_READINESS.md, docs/project-management/DECISIONS.md (D-005).
Task: create the backend Dockerfile (python slim, non-root user, uvicorn on $PORT, no secrets baked in), docker-compose.yml for local, a .dockerignore, and a short DEPLOY section in README.md with exact steps for the chosen host and Vercel. Add a startup purge job for expired runs, a cold-start friendly /health, and the frontend "server is waking up" message after 5s.
Do NOT put any key in files. Before finishing, run a secret scan (gitleaks if available, else a grep for key patterns) over the repo and git history and show the output.
Verify locally: docker build + run, /health, one benchmark run through the browser. Show real output. List what a human must do in the host dashboards (secrets, env, domains).
```
