# VeriSynth — Devpost Project Page

**Interview synthesis you can verify.**

> **Live Demo:** <https://veri-synth-rolr.vercel.app/> · **GitHub:** <https://github.com/LYK-02/VeriSynth>
> Built for the **HETIC AI Agents for Founders Challenge 2026** (target submission: Dec 17, 2026; official deadline: Dec 18, 2026, 5:00 PM Paris time).

---

## Inspiration
Early-stage founders run 10–20 customer discovery interviews and then lose hours re-reading raw notes, tallying how many customers actually mentioned a pain, and checking whether their initial hypotheses survived contact with reality. General-purpose chatbots summarize fast, but they routinely paraphrase quotes, mix up speakers, fabricate participant counts, and treat polite compliments (*"sounds nice, I'd look at it someday"*) as validation. Dedicated research tools like Dovetail or Condens are built and priced for larger research teams, not solo or pre-seed founders. *(Note: hour-loss estimates from market research are unverified background context; VeriSynth's own before/after time-saved trial `T-030` is pending human stopwatch runs.)*

## What It Does
VeriSynth turns 5–25 customer discovery transcripts (`.txt`, `.vtt`, `.md`, or pasted notes) and 1–3 upfront founder hypotheses into a **quote-verified evidence matrix**, a **rule-based hypothesis audit**, and a **founder-locked decision brief** — using only free-tier or open-weight models and zero user accounts:

1. **Pre-network local PII scrub:** Emails, phone numbers, URLs, 6+ digit IDs, and founder-supplied participant/company names are replaced with placeholders (`[EMAIL]`, `[PHONE]`, `[URL]`, `[ID]`, `[NAME]`) in local Python before any external LLM request. Raw uploads are never persisted after scrubbing.
2. **LLMs propose, code disposes:** Models extract candidate claims and cluster them into themes, **but never compute counts or verdicts**. Deterministic Python checks every extracted quote against normalized single interviewee turns (`5–60` words, exact character offsets); paraphrases and wrong-speaker lines go into an **Unverified tray** and are excluded from all numbers.
3. **Polite hypotheticals cannot inflate validation:** Claims tagged `polite_hypothetical` are tracked separately as `soft` signals in SQL and never count toward `Supported` verdicts. Themes voiced by `< 30%` of ready interviewees (`>= 150` words) display a **Weak signal** badge.
4. **Mandatory Founder Review Gate:** Brief generation (`GET /api/runs/{id}/brief`) is server-blocked (`409 NOT_LOCKED`) until a founder explicitly reviews every proposed theme (`Approve`, `Reject` with optional reason, `Merge`, `Split`, or `Rename`) and clicks **Lock & generate brief** (`0` undecided themes required).
5. **Re-verified brief & append-only audit log:** Every narrative section drafted for the brief is re-checked in Python so every quoted string and number matches database records, falling back cleanly to a deterministic template if regeneration fails. Every human action writes an append-only row to the `decisions` audit log (viewable in UI and exportable as CSV, Markdown, and JSON).
6. **One-click judge demo:** A synthetic 12-interview B2B benchmark (`P01`–`P12`, including 1 `< 150`-word `too_short` transcript and 3 planted polite false signals) runs in one click with no login required.

## How We Built It
- **Frontend:** Next.js 15 (App Router) + React 19 + TypeScript + Tailwind CSS (`Paper Trail` light theme) + SWR (`S1` Landing, `S2` New Run, `S3` Processing, `S4` Review Gate, `S5` Decision Brief, `S6` Audit Log, `S7` Expired).
- **Backend:** FastAPI (Python 3.12) + Pydantic v2 + SQLite (WAL mode, foreign keys on, parameterized SQL only, 24-hour TTL purge, 128-bit SHA-256 hashed capability tokens).
- **LLM Router & Failover:** Plain Python resumable stage pipeline (no LangChain/LangGraph; `D-001` / `D-003`) routing across free-tier/open-weight providers: **Google AI Studio Gemini → Groq → NVIDIA NIM (`build.nvidia.com`) → OpenRouter `:free` → local Ollama**, with automatic `429` cooldowns, 5xx/timeout retries, and JSON schema repair retries.
- **Verification & Quality:** `78` backend unit/API/pipeline tests (`pytest`), `14` Playwright E2E + Axe WCAG 2.1 AA accessibility specs across `1280px` / `768px` / `375px` viewports, plus fixture ground-truth checks (`tests/fixtures/expected_counts.json`).

## Challenges We Ran Into
- **Hybrid reasoning timeouts on free open-weight models:** Testing `nvidia/nemotron-3.5-super-vl-120b-a12b` initially emitted ~6.7k hidden reasoning tokens (~43 s per chunk) and tripped a 30 s HTTP timeout, while `nvidia/llama-3.1-nemotron-70b-instruct` returned HTTP `410` (retired). Auditing live `/v1/models`, disabling hidden thinking (`chat_template_kwargs: {"enable_thinking": false}`), switching to `nvidia/nemotron-3.5-lightning-30b-a3b`, raising timeout to 90 s, and parallelizing chunk extraction (`MAX_EXTRACT_WORKERS = 4`) behind a SQLite mutex cut the 12-interview `extract + cluster` runtime locally to **25.53 s** (`D-015`).
- **Accessibility contrast on semantic pills:** Automated Axe checks caught `#2E7D5B` text on tinted green badge surfaces at `4.39:1` (< `4.5:1` WCAG AA). Switching tinted badge labels to high-contrast `--ink` (`#1C1B19`) with semantic icons resolved contrast to `> 14:1` while keeping status color+icon clarity.
- **Strict narrative anti-hallucination:** Keeping LLMs from smoothing quotes or slipping unverified percentages into final prose required writing a dedicated deterministic verifier (`verify_brief_section`) with single-section regeneration and deterministic template fallback (`T-024`).

## Current Status & What's Next
- **Implemented & locally tested:** Full end-to-end text pipeline, optional Groq Whisper audio upload/transcription path (`T-031`, active when `GROQ_API_KEY` + `MODEL_TRANSCRIBE_GROQ` set), Review Gate UI, Brief + Audit exports, S1 landing page, Docker/Compose packaging, security headers, resilient rate-limit/missing-`MODEL_*` startup & retry recovery, and local demo video (`out/demo.mp4`, `2:31`, `10.34 MB`), with Vercel frontend live at <https://veri-synth-rolr.vercel.app/>.
- **Remaining before final Devpost submit:**
  - Verify Gemini, Groq (LLM + Whisper), and OpenRouter free-tier model IDs and terms in provider consoles (`T-001` / `D-007`).
  - Push latest backend fixes, confirm Render/Docker backend env (`*_API_KEY` + matching `MODEL_*`, `ALLOWED_ORIGINS=https://veri-synth-rolr.vercel.app`), capture 3 live `/usage` benchmark baselines (`T-026` / `T-033`), run the 2-person stopwatch trial (`T-030`), and upload `out/demo.mp4` to YouTube/Vimeo (`T-034`).
