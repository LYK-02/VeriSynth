# Architecture Diagram & Trust Boundaries

Related: [`docs/architecture/SYSTEM_ARCHITECTURE.md`](../../architecture/SYSTEM_ARCHITECTURE.md), [`docs/architecture/DATA_FLOW.md`](../../architecture/DATA_FLOW.md), [`docs/quality/SECURITY.md`](../../quality/SECURITY.md).

## 1. System Architecture & Trust Boundaries (Mermaid)

```mermaid
flowchart LR
  subgraph Browser["Founder Browser (Next.js 15 + SWR)"]
    UI["S1 Landing / S2 New Run / S3 Processing<br/>S4 Review Gate / S5 Brief / S6 Audit"]
    TOK["sessionStorage<br/>(X-Run-Token, no cookies)"]
  end

  subgraph Server["VeriSynth Backend (FastAPI + Python 3.12)"]
    API["REST API (/api/*)<br/>Token Auth · Rate Limits · Idempotency"]
    DB[("SQLite (WAL, FK ON)<br/>24h TTL · Cascade Delete")]
    PIPE["Resumable Pipeline Worker<br/>(max 3 concurrent runs)"]

    subgraph LocalBoundary["Local Deterministic Boundary (No Network)"]
      SCRUB["Stage 2: PII Scrubber + Turn Parser<br/>(raw text discarded after scrub)"]
      VER["Stage 5: Substring Quote Verifier<br/>(normalize_with_map, 5-60 words)"]
      SQL["Stage 7: SQL Participant Counter<br/>& Hypothesis Verdict Rules"]
      BVER["Stage 9b: Brief Quote & Number<br/>Re-verifier + Template Fallback"]
    end

    ROUTER["Provider Router<br/>429 cooldown · 5xx retry · JSON repair"]
  end

  subgraph Providers["External Free-Tier / Open-Weight Providers"]
    G["1. Google AI Studio<br/>Gemini (free tier)"]
    Q["2. Groq<br/>Open-weight LLM + Whisper (optional audio)"]
    N["3. NVIDIA NIM<br/>Open-weight Nemotron"]
    O["4. OpenRouter<br/>:free fallback"]
    L["5. Ollama (optional)<br/>Local offline model"]
  end

  UI -->|"HTTPS + X-Run-Token"| API
  TOK -.-> UI
  API <-->|"Parameterized SQL + Expected Version"| DB
  API -->|"Start / Retry"| PIPE
  PIPE --> SCRUB
  SCRUB -->|"Scrubbed chunks <= 2500 tok"| ROUTER
  ROUTER -->|"Candidate JSON claims"| VER
  VER -->|"Verified=1 claims only"| ROUTER
  ROUTER -->|"Proposed themes"| SQL
  SQL -->|"awaiting_review gate"| DB
  UI -->|"Approve / Merge / Split / Rename / Reject / Lock"| API
  API -->|"locked -> brief from approved data"| ROUTER
  ROUTER --> BVER
  BVER -->|"Verified brief or template fallback"| DB

  ROUTER --> G
  ROUTER --> Q
  ROUTER --> N
  ROUTER --> O
  ROUTER -.-> L
```

> *Notes:*
> - Groq Whisper audio transcription (`Stage 3`, `T-031`) is implemented and active when `GROQ_API_KEY` + `MODEL_TRANSCRIBE_GROQ` are configured: audio uploads (`.mp3`/`.wav`/`.m4a` `<= 25 MB`, `MAX_AUDIO_MINUTES_PER_RUN=60`) are staged ephemerally outside SQLite, transcribed via Groq Whisper, immediately locally PII-scrubbed (`Stage 2`), and deleted immediately after transcription, interview/run delete, or 24 h TTL purge.
> - External providers receive only **scrubbed** interview chunks, verified `(claim_id, type, summary, participant_id)` projections for clustering, and founder-approved themes/quotes for brief narrative drafting (plus uploaded audio if optional audio is enabled). Raw text and unverified claims never enter counts or brief prose.

---

## 2. Run State & Human Gate Sequence

```mermaid
stateDiagram-v2
  [*] --> created: POST /api/runs
  created --> ingesting: POST /start or /demo/benchmark
  ingesting --> scrubbing: Ingest & word count (>=150w ready)
  scrubbing --> transcribing: Optional audio pending
  transcribing --> extracting: Groq Whisper -> scrub -> turns (audio deleted)
  scrubbing --> extracting: Text path (local scrub + turns)
  extracting --> verifying: LLM JSON claims (verified=0)
  verifying --> clustering: Deterministic Python substring check
  clustering --> awaiting_review: LLM themes + SQL recount + hypothesis rules

  awaiting_review --> locked: POST /lock (0 proposed themes)
  locked --> generating_brief: GET /brief (on first load)
  generating_brief --> complete: Brief re-verified & saved

  ingesting --> failed_retryable: Provider/transient/INTERRUPTED
  scrubbing --> failed_retryable
  extracting --> failed_retryable
  verifying --> failed_retryable
  clustering --> failed_retryable
  failed_retryable --> extracting: POST /retry (resumes at failed_stage)

  awaiting_review --> deleted: DELETE /runs/{id} or 24h TTL
  complete --> deleted: DELETE /runs/{id} or 24h TTL
```

---

## 3. Component Summary (Verified in Code)

| Layer | Module(s) | Responsibility & Guardrails |
|---|---|---|
| Frontend (`src/frontend/`) | `app/` (`S1`–`S7`), `components/review/`, `components/brief/`, `lib/api.ts` | Client UX, SWR polling (`2s -> 4s`), `sessionStorage` token storage, optimistic Review Gate with `Idempotency-Key` & `expected_version` |
| API & Security (`src/backend/api/`, `security/`) | `main.py`, `runs.py`, `interviews.py`, `review.py`, `brief.py`, `demo.py`, `tokens.py`, `ratelimit.py` | 18 REST endpoints, constant-time SHA-256 token verification (`404 RUN_NOT_FOUND` on mismatch), IP sliding-window rate limits, CORS, security headers |
| Persistence (`src/backend/db/`) | `schema.sql`, `connection.py`, `repositories.py` | SQLite WAL, FK cascade delete, SQL `COUNT(DISTINCT participant_id)` counting, append-only `decisions` audit log, `llm_usage` & `run_events` |
| Local Pipeline (`src/backend/pipeline/`) | `ingest.py`, `scrub.py`, `transcribe.py`, `verify.py`, `audit.py`, `brief.py`, `runner.py` | Local PII scrubbing, audio header/cap validation & immediate post-Whisper cleanup, `normalize_with_map` exact substring verifier (`5–60` words), brief quote/number re-verifier, template fallback |
| LLM Router (`src/backend/llm/`) | `router.py`, `gemini.py`, `groq.py`, `nvidia.py`, `openrouter.py`, `ollama.py`, `schemas.py` | Fixed 5-provider failover order, `90s` timeout, Groq TPM bucket (`6000`), NVIDIA RPM limiter (`30`), Pydantic schema + max-2 JSON repair retries |

---

## 4. Exporting PNG / SVG for Devpost Upload

Devpost requires a static image upload of the architecture diagram:

### Option A — Mermaid CLI (`mmdc`, crisp high-DPI PNG)
1. Save the first Mermaid block above into `architecture.mmd` (or render directly via [Mermaid Live Editor](https://mermaid.live/)).
2. Run:
   ```bash
   npx -y @mermaid-js/mermaid-cli -i architecture.mmd -o verisynth-architecture.png -b "#FAF8F3" -s 2
   ```
3. Verify no API keys, host URLs with tokens, or sensitive paths appear in the exported PNG before uploading to Devpost.

### Option B — Excalidraw (recommended for editorial layout)
1. Open [Excalidraw](https://excalidraw.com/) → **More Tools → Mermaid to Excalidraw**.
2. Paste the first Mermaid flowchart above, apply light `#FAF8F3` canvas / `#1F3A5F` accent colors matching `DESIGN_SYSTEM.md`, and export as **PNG (2x, background on)**.
