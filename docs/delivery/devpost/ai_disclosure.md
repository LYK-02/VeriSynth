# AI Disclosure Statement

Related: [`docs/delivery/DEMO_GUIDE.md`](../DEMO_GUIDE.md), [`docs/architecture/INTEGRATION_SPEC.md`](../../architecture/INTEGRATION_SPEC.md), [`docs/operations/PERFORMANCE_BUDGET.md`](../../operations/PERFORMANCE_BUDGET.md), [`docs/project-management/DECISIONS.md`](../../project-management/DECISIONS.md).

VeriSynth uses **only free-tier and open-weight models at runtime**. Paid APIs, paid SDK plans, and hard-coded model IDs are prohibited (`AGENTS.md`). All runtime model IDs load from environment variables (`src/backend/config.py`) and every call writes prompt/completion token counts and latency (never content) to `llm_usage`, exposed per run via `GET /api/runs/{id}/usage` and shown inside the final Decision Brief (`Run facts`).

---

## 1. Runtime Models, Providers & Tools

| Model / Tool | Provider | Role in VeriSynth | Plan / Cost | Configured Env Var(s) | Measured Calls & Tokens / 12-Interview Run |
|---|---|---|---|---|---|
| *Pending `T-001` verification* | **Google AI Studio (Gemini)** | Primary extraction, theme clustering, brief narrative drafting | Free tier ($0; provider terms note free-tier inputs may improve Google products — disclosed in S2 consent) | `GEMINI_API_KEY`, `MODEL_EXTRACT_PRIMARY`, `MODEL_CLUSTER_PRIMARY` | **Not yet measured** (pending `T-001` console verification) |
| *Pending `T-001` verification* | **Groq** | Fallback LLM (extraction, clustering, brief) with client-side TPM limiter (`GROQ_TPM_LIMIT=6000`) | Free tier ($0; open-weight models) | `GROQ_API_KEY`, `MODEL_EXTRACT_FALLBACK_GROQ` | **Not yet measured** (pending `T-001` console verification) |
| *Pending `T-001` verification* | **Groq Whisper** | Optional audio transcription (`T-031` implemented; active when `GROQ_API_KEY` + `MODEL_TRANSCRIBE_GROQ` configured; `<= 25 MB`/file, `MAX_AUDIO_MINUTES_PER_RUN=60`) | Free tier ($0) | `GROQ_API_KEY`, `MODEL_TRANSCRIBE_GROQ`, `MAX_AUDIO_MINUTES_PER_RUN` | **Not yet measured** (mocked in tests; pending live Whisper run) |
| `nvidia/nemotron-3.5-lightning-30b-a3b` | **NVIDIA NIM (`build.nvidia.com`)** | Fallback / primary configured open-weight LLM (`NVIDIA_RPM_LIMIT=30`, `enable_thinking=false` for `nemotron-3*`) | Free tier ($0; open-weight Nemotron; ~40 RPM/model per `D-014`) | `NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `MODEL_NVIDIA` | **Pre-brief baseline (`2026-12-01`):** `12` calls (`11` extract + `1` cluster), `15,702` prompt + `6,777` completion = **`22,479` total tokens** (`25.53 s` local to `awaiting_review`, `0` retries). **Brief stage + 3-run post-`T-024` runs: not yet measured.** |
| *Pending `T-001` verification* | **OpenRouter (`:free`)** | Emergency free fallback LLM | Free tier (`:free` models, $0) | `OPENROUTER_API_KEY`, `MODEL_FALLBACK_OPENROUTER` | **Not yet measured** |
| Local model (optional) | **Ollama** | Offline fallback for local runs (`OLLAMA_BASE_URL`) | Open-weight local ($0) | `OLLAMA_BASE_URL`, `MODEL_FALLBACK_OLLAMA` | **Not yet measured** |
| Deterministic code (`Python` + `SQLite`) | Local server | PII scrubbing (`scrub.py`), exact substring quote verification (`verify.py`), SQL participant counts & hypothesis rules (`repositories.py`), brief quote/number re-verification (`brief.py`) | $0 (no LLM) | — | Deterministic (`0` LLM tokens) |

---

## 2. Benchmark `/api/runs/{id}/usage` Measurements (3-Run Disclosure Log)

Per `T-033` and `DEMO_GUIDE.md`, final submission requires pasting actual `/api/runs/{id}/usage` outputs from **3 complete benchmark runs** (covering `extract` + `cluster` + `brief` after `T-024`). Only verified measurements are recorded below:

| Run # | Date & Environment | Providers / Models Hit | Extract Calls / Tokens | Cluster Calls / Tokens | Brief Calls / Tokens | Total Calls | Total Tokens (Prompt + Completion) | Status |
|---|---|---|---|---|---|---|---|---|
| Baseline (pre-`T-024`) | `2026-12-01`, local FastAPI (`D-015`) | `nvidia`: `nvidia/nemotron-3.5-lightning-30b-a3b` | `11` calls (~`10 s`) | `1` call (`15.3 s`) | *not yet implemented in that run* | `12` | `22,479` (`15,702` + `6,777`) | Measured (partial: excludes `brief`) |
| Run 1 (full post-`T-024`) | *Pending live run* | *Pending* | *not yet measured* | *not yet measured* | *not yet measured* | *not yet measured* | *not yet measured* | Pending |
| Run 2 (full post-`T-024`) | *Pending live run* | *Pending* | *not yet measured* | *not yet measured* | *not yet measured* | *not yet measured* | *not yet measured* | Pending |
| Run 3 (full post-`T-024`) | *Pending live run* | *Pending* | *not yet measured* | *not yet measured* | *not yet measured* | *not yet measured* | *not yet measured* | Pending |

> *Target budget before measurement (`PERFORMANCE_BUDGET.md`):* ~15–35 calls and ~60k–120k tokens per 12-interview run (pre-measurement estimate; replace this note once Runs 1–3 complete on the deployed build).

---

## 3. Declaration of AI-Assisted Building

During development of VeriSynth, AI coding assistants were used strictly for **engineering and documentation drafting**, under human direction and `AGENTS.md` / `gravitas` verification gates:

| Tool / Model | Role During Development | Scope & Human Verification |
|---|---|---|
| **Antigravity coding agent** (including **Gemini 4 Hydrogen**) | Code drafting, test authoring (`pytest`, Playwright/Axe), documentation drafting, refactoring, and static/E2E verification | Every change ran against `ruff`, `black`, `pytest`, TypeScript `tsc`, ESLint, `next build`, Playwright E2E + Axe audits, and secret scans (`scripts/check.sh`), with task memory logged in `MEMORY.md` and local commits reviewed before pushing. |
| **Coding agent subagents** (`graphify-extractor` during knowledge-graph build) | Non-runtime AST/doc indexing into `graphify-out/` | Local developer tooling only; not part of the deployed VeriSynth runtime. |

No proprietary training data, unauthorized third-party interview data, or paid runtime inference keys were used anywhere in building or running VeriSynth.
