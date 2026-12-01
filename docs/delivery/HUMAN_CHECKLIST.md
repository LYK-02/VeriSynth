# Human Action Checklist (Pre-Submission)

All local coding, testing, security/acceptance checks, and written Devpost drafts are complete (`17/24` tasks done in [`TASK_TRACKER.md`](../../TASK_TRACKER.md)). This checklist covers every remaining **human, console, deployment, stopwatch, video, and Devpost** step in recommended order before **Dec 17, 2026** (official deadline: **Dec 18, 2026, 5:00 PM Paris / 9:30 PM IST**).

---

## Step 1 — Push Local Commits to GitHub
- [ ] Review local commits ahead of `origin/main`:
  ```bash
  git log --oneline origin/main..HEAD
  ```
- [ ] Verify no `.env` or secrets are staged/tracked and push to `origin/main`:
  ```bash
  ./scripts/check.sh
  git push origin main
  ```
- [ ] Confirm GitHub repository is **public**, has an open-source license (`MIT` or `Apache-2.0` per `DEPLOYMENT.md`), and renders [`README.md`](../../README.md) cleanly.

---

## Step 2 — `T-001` Verify Free-Tier Models, Limits & Terms (`D-007`, `D-014`)
*(Cannot be automated — requires logged-in provider consoles.)*

- [ ] **Google AI Studio (Gemini):**
  - [ ] Confirm free-tier model IDs for `MODEL_EXTRACT_PRIMARY` and `MODEL_CLUSTER_PRIMARY`, RPM/RPD/TPM caps, context window, and JSON output support.
  - [ ] Confirm free-tier data-use terms (matches S2 consent disclosure).
- [ ] **Groq Console:**
  - [ ] Confirm free-tier LLM ID (`MODEL_EXTRACT_FALLBACK_GROQ`) and Whisper ID (`MODEL_TRANSCRIBE_GROQ`, e.g. `whisper-large-v3-turbo`), TPM/RPM caps, and audio seconds/file-size limits (`25 MB` free tier).
- [ ] **NVIDIA NIM (`build.nvidia.com`):**
  - [ ] Save dated screenshot of free-tier terms / data-use policy and RPM limits (`~40 RPM/model`; `nvidia/nemotron-3.5-lightning-30b-a3b` already verified via `/v1/models` on `2026-12-01`).
- [ ] **OpenRouter (`:free`):**
  - [ ] Confirm active `:free` fallback model ID (`MODEL_FALLBACK_OPENROUTER`) and daily request cap.
- [ ] Save dated console screenshots in `docs/delivery/evidence/`.
- [ ] Record all verified model IDs, limits, and dates under `D-007` and `D-014` in [`DECISIONS.md`](../project-management/DECISIONS.md) and update [`ENVIRONMENT.md`](../development/ENVIRONMENT.md) defaults if needed.
- [ ] Mark `T-001` `☑` in [`TASK_TRACKER.md`](../../TASK_TRACKER.md).

---

## Step 3 — `T-003` Team Eligibility & Devpost Registration
- [ ] Confirm both teammates meet hackathon eligibility rules.
- [ ] Ensure every team member has joined the VeriSynth project team on Devpost.
- [ ] Mark `T-003` `☑` in [`TASK_TRACKER.md`](../../TASK_TRACKER.md).

---

## Step 4 — `T-026` Deploy to Free Hosts & Run Live Smoke Test (`D-005`)
*(Dockerfile, `.dockerignore`, `docker-compose.yml`, security headers, and cold-start UI notices are already ready locally.)*

- [ ] *(Optional local Docker check if Docker is installed)*:
  ```bash
  docker compose up --build
  curl -s http://127.0.0.1:8000/api/health
  ```
- [ ] **Decide backend host (`D-005`):** Choose **Render free Docker Web Service** or **Hugging Face Spaces (Docker)** and record the choice in [`DECISIONS.md`](../project-management/DECISIONS.md).
- [ ] **Deploy backend (Docker):**
  - Build context: repo root (`Dockerfile` runs non-root `appuser` and binds `$PORT`).
  - Health check path: `/api/health`.
  - Set secrets in host dashboard (**never** commit keys or bake `.env` into Docker):
    - Provider keys + verified model IDs (`GEMINI_API_KEY`, `MODEL_EXTRACT_PRIMARY`, `MODEL_CLUSTER_PRIMARY`, `GROQ_API_KEY`, `MODEL_EXTRACT_FALLBACK_GROQ`, `MODEL_TRANSCRIBE_GROQ`, `NVIDIA_API_KEY`, `MODEL_NVIDIA`, `OPENROUTER_API_KEY`, `MODEL_FALLBACK_OPENROUTER`)
    - `DATABASE_URL=/app/data/verisynth.db`
    - `ALLOWED_ORIGINS=https://<your-vercel-domain>` (update right after Vercel gives you the final URL, then restart/redeploy backend)
- [ ] **Deploy frontend (Vercel Hobby free tier):**
  - Root Directory: `src/frontend` · Framework Preset: `Next.js`.
  - Env var: `NEXT_PUBLIC_API_BASE=https://<your-backend-url>` (no trailing slash).
- [ ] **Verify in a fresh incognito browser (no login) against [`ACCEPTANCE_CRITERIA.md`](../quality/ACCEPTANCE_CRITERIA.md) `A1`–`A16`:**
  - [ ] `GET https://<your-backend-url>/api/health` returns `200` with boolean provider flags only (no keys).
  - [ ] Click **Try the 12-interview benchmark** on S1 → cold-start notice appears if > 5 s → reaches Review Gate (`A1`, `≤ 4 min`).
  - [ ] Confirm weak-signal badge (`< 30%`), `H2 Contradicted` (`polite_hypothetical` excluded), Approve/Reject/Merge/Split/Rename, 8 s Undo, Lock gate, `.md`/`.json` brief downloads, Audit CSV export, and **Delete this run**.
  - [ ] Check browser DevTools Network tab: zero API keys or raw secrets exposed.
- [ ] Mark `T-026` `☑` in [`TASK_TRACKER.md`](../../TASK_TRACKER.md).

---

## Step 5 — `T-030` Run 2-Person Stopwatch Trials & Generate Report
*(Protocol sheet [`time_trial_sheet.md`](evidence/time_trial_sheet.md) and [`scripts/time_report.py`](../../scripts/time_report.py) are already built and tested.)*

- [ ] Have **2 reviewers** time **both modes** on the exact same 12 benchmark interviews (`tests/fixtures/benchmark/P01.txt`–`P12.txt`, `tests/fixtures/hypotheses.json`):
  - **Manual (`manual`):** Read all 12 transcripts, log themes/quotes/counts in a spreadsheet, evaluate all 3 hypotheses, and write a brief (`start -> finished brief`).
  - **VeriSynth (`verisynth`):** Click **Try the 12-interview benchmark** → wait for pipeline (`pipeline_only_minutes`) → make real Review Gate decisions + lock + download `.md`/`.json` (`human_review_minutes`).
- [ ] Record actual measured results (never estimates) into `docs/delivery/evidence/trials.csv`.
- [ ] Generate the measured Markdown report:
  ```bash
  python3 scripts/time_report.py docs/delivery/evidence/trials.csv --output docs/delivery/devpost/time_saved_report.md
  ```
- [ ] Update `COPY.home` (`timeSavedStatus`, `timeSavedCards`, `timeSavedBody`) in [`src/frontend/lib/copy.ts`](../../src/frontend/lib/copy.ts) with the measured mean/min/max minutes, commit, and redeploy Vercel.
- [ ] Mark `T-030` `☑` in [`TASK_TRACKER.md`](../../TASK_TRACKER.md).

---

## Step 6 — `T-033` Finalize Devpost Live `/usage` Numbers & Architecture PNG
*(Drafts are ready in [`docs/delivery/devpost/`](devpost/).)*

- [ ] Run **3 complete benchmark runs** (`extract + cluster + brief`) on the public deployed app and inspect `GET /api/runs/{id}/usage` (or `Run facts` in the downloaded brief JSON).
- [ ] Paste the real 3-run calls & prompt/completion token counts into [`docs/delivery/devpost/ai_disclosure.md`](devpost/ai_disclosure.md) (and update [`PERFORMANCE_BUDGET.md`](../operations/PERFORMANCE_BUDGET.md)).
- [ ] Export the Mermaid diagram from [`docs/delivery/devpost/architecture_diagram.md`](devpost/architecture_diagram.md) to PNG using Mermaid CLI or Excalidraw (`2x`, `#FAF8F3` light paper background) and verify no keys/private URLs appear in the image.
- [ ] Mark `T-033` `☑` in [`TASK_TRACKER.md`](../../TASK_TRACKER.md).

---

## Step 7 — `T-034` Record & Upload Demo Video (`≤ 3 min`)
*(Follow the 2:45 script in [`DEMO_GUIDE.md`](DEMO_GUIDE.md).)*

- [ ] Prep before recording:
  - Zoom browser to `125%`, turn captions on, close/blur any terminal tabs or `.env` windows containing keys, and warm up the free backend host right before recording.
- [ ] Record **≤ 3:00** walkthrough covering:
  - `0:00–0:15` Problem framing (12 transcripts, chatbots miscounting/paraphrasing)
  - `0:15–0:35` Public deployed URL + one-click **Try the 12-interview benchmark** (or custom upload)
  - `0:35–0:55` S3 Processing (local PII scrub, deterministic verify, free-tier failover)
  - `0:55–2:10` **S4 Review Gate** (open theme with highlighted verbatim quotes, **reject a polite hypothetical**, merge two themes, weak-signal badge `< 30%`, `H2 Contradicted`)
  - `2:10–2:35` Lock → Decision Brief (`.md`/`.json`) → Audit Log
  - `2:35–2:45` Measured Time-Saved summary + free-models-only note
- [ ] Scrub every video frame for accidental secrets/tokens, upload publicly (or unlisted per Devpost rules) to YouTube/Vimeo, and verify playback in a **logged-out incognito browser**.
- [ ] Mark `T-034` `☑` in [`TASK_TRACKER.md`](../../TASK_TRACKER.md).

---

## Step 8 — `T-035` Submit on Devpost (Target: Dec 17, 2026)
- [ ] Complete [`docs/delivery/devpost/submission_checklist.md`](devpost/submission_checklist.md) and [`docs/operations/PRODUCTION_READINESS.md`](../operations/PRODUCTION_READINESS.md).
- [ ] Paste finalized Devpost text from [`docs/delivery/devpost/`](devpost/) (`project_page.md`, `ai_disclosure.md`, `time_saved_report.md`, `human_judgment.md`, `responsible_ai.md`), upload the architecture PNG, and attach the public GitHub repo, Vercel live link, and YouTube/Vimeo video link.
- [ ] Test the submitted public link from Devpost in a **fresh logged-out incognito window** end-to-end.
- [ ] Save a confirmation screenshot in `docs/delivery/evidence/` and mark `T-035` `☑` in [`TASK_TRACKER.md`](../../TASK_TRACKER.md).
- [ ] Keep deployed hosts and free-tier keys live (and check `/health` + benchmark smoke per [`OBSERVABILITY.md`](../operations/OBSERVABILITY.md)) through **Jan 8, 2027**.
