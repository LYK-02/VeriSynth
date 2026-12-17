# Devpost Submission & Release Checklist

Related: [`docs/delivery/HUMAN_CHECKLIST.md`](../HUMAN_CHECKLIST.md), [`docs/delivery/DEMO_GUIDE.md`](../DEMO_GUIDE.md), [`docs/quality/ACCEPTANCE_CRITERIA.md`](../../quality/ACCEPTANCE_CRITERIA.md), [`docs/quality/SECURITY.md`](../../quality/SECURITY.md), [`TASK_TRACKER.md`](../../../TASK_TRACKER.md).

> Hackathon: **HETIC AI Agents for Founders Challenge 2026**
> Live frontend: **<https://veri-synth-rolr.vercel.app/>** · Repo: **<https://github.com/LYK-02/VeriSynth>**
> Official deadline: **Dec 18, 2026, 5:00 PM Paris time (9:30 PM IST)** · Internal target: **Dec 17, 2026**

---

## 1. Local Code & Verification Status (Observed)
- [x] **Repo, lint & backend suite:** `./scripts/check.sh` clean — secret hygiene scan (repo + git history), fixture validation (`FIXTURES OK`), `ruff`, `black`, and `78/78` pytest tests passing (including `expected_counts.json` parity, planted fake rejection, Review Gate locks, brief re-verification, Groq Whisper audio path `T-031`, paired `MODEL_*` + 429 burst recovery, and cascade/audio delete).
- [x] **Frontend build, typecheck, lint & E2E + Axe:** `typecheck` (`0` errors), `next lint` (`0` warnings/errors), zero hard-coded hex, `next build` (`7/7` routes, `121–135 kB` First Load JS), and `14/14` Playwright E2E + Axe WCAG tests passing across `1280px` / `768px` / `375px` (`S1`–`S6`, including S2/S3 audio upload flow and S4 `How computed` modal alignment).
- [x] **Deployment packaging (`T-026` local):** Non-root `Dockerfile`, `.dockerignore`, `docker-compose.yml`, security headers (`X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, `Content-Security-Policy`), and `5 s` cold-start UI notices verified locally.
- [x] **Time-saved tooling (`T-030` local):** `docs/delivery/evidence/time_trial_sheet.md` and `scripts/time_report.py` implemented and unit-tested.
- [x] **Devpost written drafts (`T-033`):** `project_page.md`, `architecture_diagram.md`, `ai_disclosure.md`, `time_saved_report.md`, `human_judgment.md`, `responsible_ai.md`, and this checklist created in `docs/delivery/devpost/`.
- [x] **Vercel frontend & local demo video (`T-026` / `T-034` partial):** Next.js frontend live at <https://veri-synth-rolr.vercel.app/>; `out/demo.mp4` (`2:31`, `10.34 MB`, 1080p H.264/AAC + burned captions) rendered and verified locally from a real benchmark run.

---

## 2. Open Human / Live-Host Actions Before Submission
- [ ] **`T-001` Provider console verification (`D-007`, `D-014`):** Verify free model IDs, RPM/TPM/daily limits, and data-use policy screenshots for Google AI Studio (Gemini), Groq (LLM + Whisper), NVIDIA NIM (`build.nvidia.com`), and OpenRouter (`:free`); record in `DECISIONS.md`.
- [ ] **`T-003` Team eligibility & Devpost registration:** Confirm teammate eligibility and verify all team members joined the Devpost project.
- [ ] **`T-026` Live backend redeploy & smoke test (`D-005`):** Push latest backend resilience fixes, ensure backend host (`Render` Docker free tier or HF Space) has paired `*_API_KEY` + `MODEL_*` vars and `ALLOWED_ORIGINS=https://veri-synth-rolr.vercel.app`, and verify `/api/health` (`200`, booleans only) + full benchmark run on <https://veri-synth-rolr.vercel.app/> in a fresh incognito browser (`A1`–`A16`).
- [ ] **`T-033` 3-run live `/usage` + PNG architecture export:** Run 3 full benchmark runs (`extract + cluster + brief`) via `GET /api/runs/{id}/usage` on the deployed build, fill the 3-run table in `ai_disclosure.md`, and export `architecture_diagram.md` to PNG via Mermaid CLI or Excalidraw.
- [ ] **`T-030` Stopwatch trials:** Run 2-person paired manual vs VeriSynth trials on the 12 benchmark interviews, record `docs/delivery/evidence/trials.csv`, generate `docs/delivery/devpost/time_saved_report.md` via `scripts/time_report.py`, and update S1 (`src/frontend/lib/copy.ts` / `app/page.tsx`) with measured minutes.
- [ ] **`T-034` Publish demo video (<= 3 min):** Upload verified local `out/demo.mp4` (`2:31`, `10.34 MB`) publicly/unlisted on YouTube/Vimeo and confirm logged-out playback.
- [ ] **`T-035` Final Devpost submit (Dec 17):**
  - [ ] Confirm GitHub repo (`https://github.com/LYK-02/VeriSynth`) is public, LICENSE present, and `README.md` setup tested cleanly.
  - [ ] Paste all Devpost sections (`project_page.md`, `ai_disclosure.md`, `time_saved_report.md`, `human_judgment.md`, `responsible_ai.md`) and upload architecture PNG + video link.
  - [ ] Test <https://veri-synth-rolr.vercel.app/> in a **fresh logged-out incognito browser** (`A1`–`A16`, cold-start notice, benchmark to brief download, delete run).
  - [ ] Save submission confirmation screenshot and keep deployed hosts + keys active through **Jan 8, 2027**.
