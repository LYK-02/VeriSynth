# VeriSynth — Detailed Presentation Plan & Storyboard

> **Purpose:** Complete, source-verified presentation brief and slide-by-slide plan covering **what** we built, **why** we built it, **for whom** we built it, **the problem** it solves, **the UI ("Paper Trail")**, **the real engineering problems we faced and how we solved them**, and a **ready-to-use slide deck + demo script**.
>
> **Event / Context:** HETIC AI Agents for Founders Challenge 2026 (internal target: Dec 17, 2026; official deadline: Dec 18, 2026, 5:00 PM Paris / 9:30 PM IST).
> **Repository:** [`LYK-02/VeriSynth`](https://github.com/LYK-02/VeriSynth) · **Tagline:** *Interview synthesis you can verify.*

---

## 1. One-Line Pitch & Core Thesis

- **Elevator Pitch:** VeriSynth turns **5–25 raw customer-discovery interviews** and **1–3 upfront founder hypotheses** into a **quote-verified evidence matrix**, a **rule-based hypothesis audit**, and a **founder-locked decision brief** — using **only free-tier or open-weight LLMs**, **zero user accounts**, and a **mandatory human Review Gate**.
- **Core Architectural Thesis:** **LLMs propose, deterministic code disposes, and humans judge.**
  - Models extract candidate claims and propose theme groupings, **but never compute participant counts, never write unverified quotes into outputs, and never decide hypothesis verdicts**.
  - Deterministic Python and SQLite verify every quote (`5–60` words, exact normalized substring on interviewee turns only), count unique ready participants (`COUNT(DISTINCT participant_id)`), quarantine polite compliments as non-supporting signals, and lock brief generation on the server until the founder explicitly resolves every theme.

---

## 2. Why We Built It

Early-stage founders are told to "talk to customers," so they run 10–20 discovery interviews — and then hit a trust and time bottleneck when trying to synthesize what they heard:

1. **General-purpose AI chatbots hallucinate trust:** ChatGPT/Claude-style summaries feel fast, but they routinely **paraphrase quotes**, **mix up speakers** (attributing the founder's leading question to the customer), **invent or miscount participant numbers** (counting one vocal interviewee three times as "3 users"), and treat **polite hypothetical encouragement** (*"sounds nice, I'd look at it someday"*) as proof that a product hypothesis is validated.
2. **Existing research tools aren't built for pre-seed founders:** Dedicated UX research platforms (such as Dovetail, Condens, or Looppanel) are priced and architected for multi-seat research teams with accounts, persistent repositories, and paid plans.
3. **Free-model constraints demand discipline:** Building strictly on **free-tier / open-weight models ($0 runtime)** means models have lower rate limits, occasional deprecations, and higher JSON/reasoning variability. Instead of trusting model prose, VeriSynth wraps free models in deterministic code guardrails so reliability comes from engineering, not expensive API tiers.
4. **Judgment cannot be outsourced:** Deciding whether 5 customers share an urgent workflow pain or 3 customers were just being polite determines months of startup roadmap. AI should eliminate hours of manual transcript cross-referencing while keeping editorial and strategic judgment squarely with the founder.

---

## 3. For Whom We Built It (Personas & Scope Boundaries)

| Persona | Profile | Core Pain & Need | How VeriSynth Serves Them |
|---|---|---|---|
| **P1 — Aisha (Primary)** | Solo pre-seed founder with ~15 recorded calls or messy field notes; medium tech comfort (no CLI). | Spends hours re-reading transcripts; fears confirmation bias; needs exact counts, real quotes, and a clear *"is my hypothesis supported or contradicted?"* answer. | Simple 3-step upload/paste flow (`/new`), upfront hypothesis entry, and visual Review Gate (`/runs/[id]/review`) with highlighted quotes and one-click Approve/Merge/Split/Rename/Reject. |
| **P2 — Dev (Secondary)** | Technical co-founder evaluating evidence quality and methodology. | Distrusts black-box AI percentages and wants reproducible exports for team/investor memos. | Machine-readable `.json` + `.md` brief exports, *"How this was verified"* method note, `GET /api/runs/{id}/usage` token telemetry, and append-only Audit Log (`/runs/[id]/audit`) with CSV export. |
| **P3 — Hackathon Judge** | Evaluator spending 5–10 minutes reviewing the live app without creating an account. | Needs zero-signup testing, an instant representative dataset, a visible human-in-the-loop checkpoint, and honest AI/privacy disclosures. | One-click **Try the 12-interview benchmark** on `/` (no login), pre-loaded synthetic B2B pack (`P01`–`P12`), enforced Review Gate, and Responsible AI / AI Disclosure documentation. |
| **Anti-Persona (Out of Scope)** | Enterprise research teams. | Multi-user permissions, persistent cross-project knowledge bases, CRM writes, or live Zoom/Meet recording bots. | Explicitly excluded (`SCOPE.md`): no accounts, no cross-run memory, 24-hour ephemeral TTL, English-only, max 25 interviews/run. |

---

## 4. The Problem It Solves (Problem → Mechanism Mapping)

| Real-World Synthesis Problem | VeriSynth Solution in Code | Where It Lives |
|---|---|---|
| **1. Confirmation bias after calls** | Founders state **1–3 concrete hypotheses upfront** (10–240 chars) before analysis starts, so the pipeline tests beliefs rather than cherry-picking takeaways. | `S2 New Run`, `hypotheses` table (`idx 1..3`) |
| **2. "Polite hypothetical" false positives** | Prompts distinguish `paid_signal`/pain from `polite_hypothetical`. In code, `polite_hypothetical` is classified only as `soft` and **can never count toward `Supported`**. | `extract.md`, `repositories.compute_hypothesis_verdict` |
| **3. Paraphrased quotes & speaker mix-ups** | Deterministic verifier normalizes both sides (`NFKC`, lowercase, curly→straight quotes, dash folding, whitespace collapse) and requires an **exact substring match** (`5–60` words) inside `interviewee` turns only (or `unknown` when unlabeled). Non-matches go to the **Unverified tray** with exact reason (`not_found`, `wrong_speaker`, `too_short`, `too_long`) and are excluded from all counts. | `src/backend/pipeline/verify.py`, `src/backend/util/normalize.py` |
| **4. Miscounted or verbosity-skewed totals** | Participant counts come strictly from SQL **`COUNT(DISTINCT participant_id)`** over `ready` interviews (`>= 150` words). If `P01` repeats the same pain 3 times, `P01` counts as **`1`** participant. `too_short` interviews (like `P12`, 67 words) are excluded from the denominator (`N=11`) and disclosed. Themes `< 30%` carry a **Weak signal** badge. | `src/backend/db/repositories.py` (`WEAK_SIGNAL_THRESHOLD = 0.30`) |
| **5. AI rubber-stamping without oversight** | Pipeline halts at `awaiting_review`. `GET /api/runs/{id}/brief` returns **`409 NOT_LOCKED`** until locked; `POST /api/runs/{id}/lock` returns **`409 UNDECIDED_THEMES`** while any active theme remains `proposed`. Every decision writes an append-only row to `decisions`. | `src/backend/api/review.py`, `brief.py`, `decisions` table |
| **6. Sensitive PII sent to free-tier LLMs** | Regexes + user-supplied names (up to 30) scrub emails (`[EMAIL]`), phones (`[PHONE]`), URLs (`[URL]`), 6+ digit/SSN IDs (`[ID]`), and names (`[NAME]`) **locally before any network call**, while protecting speaker tags (`P01:`, `Interviewer:`). Raw uploads are not persisted after scrub; runs auto-purge after `24 h` (or immediately via `Delete this run`). | `src/backend/pipeline/scrub.py`, `security/tokens.py`, `main.py` |
| **7. Free-tier rate limits & outages** | Automatic 5-provider failover (`Gemini -> Groq -> NVIDIA NIM -> OpenRouter :free -> Ollama`), `429` cooldowns, `90 s` timeout with 5xx retry, client-side Groq TPM / NVIDIA RPM limiters, max-3 concurrent run cap, and stage-resumable `POST /retry`. | `src/backend/llm/router.py`, `pipeline/runner.py` |

### Hypothesis Verdict Rules (100% Deterministic in SQL/Python)

For `N` ready interviews (`>= 150` words), `S` unique supporting participants, and `C` unique contradicting participants (where participants with both support and contradiction land in `mixed`, and `polite_hypothetical` stays `soft`):

- **Supported:** `S / N >= 0.50` **and** `C / N < 0.20`
- **Contradicted:** `C / N >= 0.30` **and** `C > S`
- **Insufficient:** `(S + C) / N < 0.30`
- **Mixed:** all other decisive patterns

---

## 5. What We Built (Architecture, Stack & Benchmark)

### Tech Stack (Zero Paid Dependencies)

- **Frontend (`src/frontend/`):** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS (`Paper Trail` tokens), SWR (`D-010`, lightweight polling/cache), Lucide React (`16px` icons), self-hosted variable `.woff2` fonts via `next/font/local`.
- **Backend (`src/backend/`):** FastAPI (Python 3.12), Pydantic v2, `httpx`, SQLite (stdlib `sqlite3` with `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=5000`, parameterized SQL only). No LangChain/LangGraph (`D-001`/`D-003`).
- **REST Surface:** 18 documented endpoints under `/api/*`, authenticated by 128-bit random capability tokens (`secrets.token_urlsafe(16)`), stored server-side only as SHA-256 hashes (`token_hash`) checked via `hmac.compare_digest` (`404 RUN_NOT_FOUND` on mismatch), plus sliding-window IP rate limits (`120/min` read, `20/min` write, `10/hr` create) and `60 s` `Idempotency-Key` support.
- **Deployment Target (`D-005`):** Non-root Docker container (`Dockerfile`, Python `3.12-slim`, `appuser`, `$PORT` binding, `/api/health` healthcheck) for **Render free Docker Web Service** (or Hugging Face Spaces) + **Vercel Hobby** for `src/frontend/`.

### End-to-End Pipeline State Machine

```
created -> ingesting -> scrubbing -> [transcribing*] -> extracting -> verifying -> clustering
                                                                                       |
complete <- generating_brief <- locked <------------- (Founder Review Gate) -----------+
```
*(Side states: `failed_retryable`, `failed_final`, `expired`, `deleted`. Optional `transcribing` runs only for `.mp3`/`.wav`/`.m4a` uploads when Groq Whisper is enabled; staged audio is scrubbed and deleted immediately after transcription.)*

### 12-Interview Synthetic Benchmark Pack (`tests/fixtures/`)

Designed to prove correctness, anti-bias, and failure modes in one click:
- **11 `ready` interviews (`P01`–`P11`, `261–352` words)** + **1 `too_short` interview (`P12`, `67` words)** → denominator is strictly **`N = 11`**.
- **4 seeded themes:** `7/11`, `5/11`, `4/11`, and a **`2/11` Weak signal** theme (`< 30%`).
- **Built-in traps:**
  - `P01` repeats the primary pain 3 times → must count as **`1`** participant, not `3`.
  - `P04`, `P09`, `P10` contain **3 polite hypotheticals** (`"sounds nice..."`) → `H2` stays **`Contradicted`** instead of falsely flipping to `Mixed`.
  - `P04` (`Sam T.`) & `P09` (`Sam K.`) include similar names, and `P06` opens with an `Interviewer:` OCR question → tests speaker attribution and wrong-speaker rejection.
  - `H1` resolves **`Supported` (`7/11`)**, `H2` **`Contradicted`**, `H3` **`Insufficient` (`S=1, C=1, soft=1`)**.

### Verified Quality Baseline (Local Run State)

- **Backend suite (`./scripts/check.sh`):** `78/78` pytest tests passing (ingest, scrub, router/failover, `429` burst recovery, unpaired `MODEL_*` validation, extract, verify including planted fake quote rejection, cluster, resumable runner, brief re-verification, audio transcription incl. Whisper-only config, time-report, and all 18 API endpoints incl. `>20`-event provider persistence and `/retry` cooldown reset), `ruff` clean, `black` clean, fixture validator `FIXTURES OK`, and repo + git-history secret scan clean.
- **Frontend suite:** `0` TypeScript errors, `0` ESLint warnings/errors, `7/7` static routes built (`104–135 kB` First Load JS, well within `200 kB` budget), `14/14` Playwright E2E tests passing across `1280px` desktop, `768px` tablet, and `375px` mobile with **`0` Axe WCAG 2.1 AA violations** and zero horizontal overflow.

---

## 6. The UI — "Paper Trail" Design System & Screens (`S1`–`S7`)

### Visual & Editorial Identity (`DESIGN_SYSTEM.md`)

VeriSynth intentionally avoids dark-mode "AI glow" templates, purple gradients, and hype copy. It is designed as a **calm, editorial evidence file on paper** (`D-009` light mode only):
- **Palette:** Warm paper `#FAF8F3` (`--paper`), crisp white cards `#FFFFFF` (`--surface`), deep ink `#1C1B19` (`--ink`), muted secondary `#6B675F` (`--muted`), subtle borders `#E3DED3` (`--rule`), cobalt `#1F3A5F` (`--accent`), warm quote highlight `#FFE58A` (`--highlight`), and semantic meaning colors (`--verified` `#2E7D5B`, `--weak` `#C98A1B`, `--rejected` `#B23A3A`).
- **Typography:** `Source Serif 4` (headings and italic verbatim quotes), `Inter` (clean 16–18px body), `JetBrains Mono` (participant/hypothesis IDs like `P01`, `H2`, and `tabular-nums` counts).
- **Brand Mark:** Flat Paper Trail document-with-verified-check SVG logo (`AppShell.tsx`) + matching `app/icon.svg` favicon.
- **Accessibility by default:** Minimum `40px` hit targets, `2px` focus rings, icon + text on every status badge (never color alone), keyboard navigation, focus-trapped modals, and `aria-live="polite"` status announcements.

### Screen-by-Screen Walkthrough (Screenshots in `src/frontend/test-results/`)

1. **`S1` Landing (`/`)** — `s1_landing_1280.png`, `s1_landing_375.png`
   - Asymmetric desktop split (`1fr / 1.15fr`): left side has serif headline *"Interview synthesis you can verify"*, plain subhead, and two CTAs (**Try the 12-interview benchmark** and **Use my interviews**); right side displays `ReviewSpecimen` showing real benchmark ground truth (`H2 Contradicted`, `7/11` Approved theme + `P01` verbatim quote, `2/11` Weak signal).
   - Followed by **How it works** (5-step card row), **Time saved** (explicitly displays `"Stopwatch trial pending (T-030)"` — no fake/projected numbers), and **Responsible AI & privacy boundary** + full disclosure modal.
2. **`S2` New Run (`/new`)** — `s2_desktop_1280.png`, `s2_mobile_375.png`
   - Single-column 3-card setup:
     1. **Hypotheses to test:** 1–3 `<textarea rows={2}>` inputs (10–240 chars with live counter) to lock beliefs before analysis.
     2. **Customer interviews:** Drag-and-drop (`.txt`, `.vtt`, `.md` `<= 1 MB`; plus `.mp3`, `.wav`, `.m4a` `<= 25 MB` when Groq Whisper is enabled) + **Paste notes** tab, editable participant labels (`P01`…), word-count & `Too short (<150 words)` / duplicate warnings, and `X of 5 minimum ready interviews` progress.
     3. **Privacy & PII scrubbing:** Up to 30 custom participant/company names to replace with `[NAME]`, plus a required consent checkbox disclosing free-tier provider terms.
3. **`S3` Processing (`/runs/[id]/processing`)** — `s3_processing_1280.png`, `s3_processing_375.png`
   - Live pipeline `Stepper` (`Ingest`, `Scrub`, `Transcribe*`, `Extract`, `Verify`, `Cluster`, `Review`), adaptive `2s -> 4s` SWR polling, active provider indicator (showing automatic failover switches), `5s` cold-start waiting notice (`useColdStartNotice`), collapsed diagnostic event log, `Retry stage` / `Start over` / `Delete this run`, and automatic redirect to `S4` once `awaiting_review` is reached.
4. **`S4` Review Gate (`/runs/[id]/review` — Core Screen)** — `s4_review_1280.png`, `s4_review_tablet_768.png`, `s4_review_mobile_375.png`
   - **Desktop (`1280px`):** Sticky/top run summary bar + **Lock & generate brief** button (disabled until `0` undecided themes remain). Left column (`40%`): Hypothesis audit cards (`Supported` / `Contradicted` / `Insufficient` / `Mixed` + `"How computed"` modal) and Theme list (`CountBar`, `Weak signal` badge `< 30%`, single-row `Approve / Reject / Rename / Split / Merge` buttons). Right column (`60%`): **Verified evidence** grouped by participant with `QuoteBlock`s and `±300`-char `Jump to context` `<mark>` highlights, plus the **Unverified tray** tab showing rejected/paraphrased quotes and why code blocked them.
   - **Interactions:** Inline one-line reject reason, `MergeThemesModal` (pick 2+ themes), `SplitThemeDrawer` (drag or `<select>` claims into 2+ groups), `8s` compensating Undo toast, optimistic updates with `expected_version` (`VERSION_CONFLICT` auto-refresh), and full keyboard flow (`ArrowUp/Down`, `A` approve, `R` reject, `?` shortcuts modal).
   - **Responsive:** Right slide-over drawer on tablet (`768px`); list-to-fullscreen evidence view with sticky action bar on mobile (`375px`).
5. **`S5` Decision Brief (`/runs/[id]/brief`)** — `s5_brief_1280.png`, `s5_brief_mobile_375.png`
   - Server-blocked (`409 NOT_LOCKED`) until review lock. Displays Run Facts (interviews, date, models used), Executive Summary, Hypothesis Verdicts, Approved Themes with footnote-style verified quotes, Contradictions & Weak Signals, **What founder rejected (Appendix)**, and **"How this was verified"** method note.
   - Includes template-fallback disclosure banner if used, clean serif `@media print` styling, `.md` and `.json` file downloads, link to Audit Log, and `Delete this run`.
6. **`S6` Audit Log (`/runs/[id]/audit`)** — `s6_audit_1280.png`, `s6_audit_mobile_375.png`
   - Append-only chronological table (stacked cards on mobile) of every `approve`, `reject`, `merge`, `split`, `rename`, `lock`, `undo`, and `retry_stage` with `Before -> After` summaries, action filters, pagination, and formula-safe CSV export (`csvSafeCell`).
7. **`S7` Expired / Not Found (`/expired`)**
   - Clear message when a run is deleted or exceeds the 24-hour TTL, with a one-click *Start a new run* recovery action.

---

## 7. Problems We Faced & How We Solved Them

Every challenge below was encountered during implementation, E2E/Axe auditing, or live model testing — and resolved with concrete code and regression tests:

### Challenge 1: Hybrid-Thinking Free Model Timeouts & Retired Model IDs (`D-015`)
- **Problem:** When testing live NVIDIA NIM extraction with `nvidia/nemotron-3.5-super-vl-120b-a12b`, the model defaulted to hidden chain-of-thought reasoning, generating **~6,766 hidden reasoning tokens (~43 s per interview chunk)** and tripping our `30 s` HTTP timeout (`PROVIDER_UNAVAILABLE`). Meanwhile, candidate `nvidia/llama-3.1-nemotron-70b-instruct` returned **HTTP `410` (retired)**, and sequential extraction across 11 interviews threatened the `4-minute` demo budget (`A1`).
- **How We Solved It:**
  1. Queried NVIDIA's live `/v1/models` endpoint across all `30` active models and benchmarked fast candidates end-to-end against our 12-interview pack, selecting `nvidia/nemotron-3.5-lightning-30b-a3b`.
  2. Updated `NvidiaProvider._build_payload` to pass `chat_template_kwargs: {"enable_thinking": false}` for `nvidia/nemotron-3*` models.
  3. Raised `DEFAULT_TIMEOUT_SECONDS` from `30.0` to `90.0` (`src/backend/llm/base.py`), hardened JSON validation (`schemas.py`) to strip `<think>` prefixes, inline markdown fences, and literal `"null"` strings, and parallelized chunk extraction (`MAX_EXTRACT_WORKERS = 4`) behind a thread-safe `ProviderRouter.db_lock`.
  - **Result:** Live local 12-interview `extract + cluster` dropped to **`25.53 s`** (`12/12` calls OK, `0` retries, `22,479` total tokens).

### Challenge 2: Keeping LLMs from Smoothing Quotes or Inventing Stats in the Final Brief (`T-024`)
- **Problem:** Even after verifying extracted quotes, an LLM writing the final Executive Summary or theme prose can subtly alter a quote's wording or hallucinate an unverified percentage/count.
- **How We Solved It:** Built a dedicated deterministic re-verifier (`verify_brief_section` in `src/backend/pipeline/brief.py`) that scans every narrative section for blockquotes, double/curly/single quotes, `Pxx`/`Hx` references, ratios, percentages, and counts against SQLite truth. On mismatch, VeriSynth regenerates that single section once; if it still fails or all free providers are unavailable, it falls back cleanly per-section (or for the whole brief) to deterministic template prose.

### Challenge 3: Vercel Build Crash from `next/font/google` (`Source_Serif_4`)
- **Problem:** Local `next build` passed because `.next/cache` already held cached font assets, **but Vercel's fresh cacheless build (`Next.js 15.5.29`) crashed** on `Source_Serif_4` with `TypeError: Cannot read properties of null (reading '1')` in `@next/font/dist/google/loader.js` because Google Fonts returned a font URL without a `.woff/.woff2` suffix.
- **How We Solved It:** Switched `src/frontend/app/layout.tsx` to `next/font/local` and committed the 4 self-hosted Latin variable `.woff2` files (`Source Serif 4` normal/italic, `Inter`, `JetBrains Mono`) under `src/frontend/app/fonts/`. Verified with a completely deleted `.next` directory: `next build` passes offline and deterministically on Vercel with identical CSS font variables.

### Challenge 4: WCAG 2.1 AA Contrast Failure on Semantic Status Badges
- **Problem:** Automated `@axe-core/playwright` accessibility audits caught `#2E7D5B` green text on tinted green badge backgrounds at **`4.39:1` contrast** — just below the `4.5:1` WCAG AA threshold.
- **How We Solved It:** Kept the calm tinted badge fills and colored Lucide status icons (`16px`), while switching badge text to high-contrast `--ink` (`#1C1B19`), lifting contrast to **`> 14:1`** and achieving **`0` Axe violations** across `S1`–`S6` at desktop and mobile viewports.

### Challenge 5: S4 Action Button Wrapping, Mobile Overflow & Optimistic Race Conditions
- **Problems:**
  1. Visual screenshot review (`s4_review_1280.png`) showed the `Merge` button wrapping alone onto a second row below `Approve / Reject / Rename / Split` because `Button.tsx`'s base `px-4` overrode `px-2` in Tailwind's CSS cascade.
  2. On `375px` mobile, single-line `<input>` hypothesis fields clipped long beliefs, and `"Optional, e.g. P01 (default)"` overflowed.
  3. Rapid clicks, multi-tab edits, or Next.js `useSearchParams()` updates during `ArrowUp/Down` keyboard navigation risked duplicate audit rows or focus jumps.
- **How We Solved It:**
  1. Added explicit `SIZE_CLASSES` (`md` vs `sm`) in `Button.tsx` so all 5 `ThemeRow` actions sit on one aligned row on `1280px` desktop.
  2. Converted hypothesis inputs to wrapping `<textarea rows={2}>`, tightened copy, and built mobile-first cards + full-screen S4 evidence drawer.
  3. Combined `expected_version` optimistic locking (`VERSION_CONFLICT` auto-refresh), `60 s` `Idempotency-Key` deduplication, an `inFlightRef` Set blocking double-clicks, an `8 s` compensating Undo toast, and one-time URL `?theme=` hydration (`didInitThemeRef` + `popstate`).

### Challenge 6: Stale UI Rule Copy vs. Backend Thresholds (Caught in Pre-Release Audit)
- **Problem:** A pre-release doc-to-code audit discovered `COPY.review.howComputedRules` in `src/frontend/lib/copy.ts` still described old `40%`/`2x` wording, whereas `repositories.py` and `VALIDATION_RULES.md` actually enforced `>= 50%` support (`< 20%` contradict), `>= 30%` contradict (`C > S`), and `< 30%` decisive insufficient.
- **How We Solved It:** Updated `copy.ts` to match the exact implemented thresholds in `repositories.py` and `VALIDATION_RULES.md`, ensuring zero discrepancy between UI explanation, brief method note, and SQL rules.

### Challenge 7: Safe Optional Audio Support Under Strict Privacy & Free-Tier Caps (`T-031`)
- **Problem:** Supporting `.mp3`/`.wav`/`.m4a` audio uploads adds three risks: spoofed binary files, exceeding Groq Whisper's `25 MB` free limit or `60 min` cap, and persisting raw audio containing voices/PII.
- **How We Solved It:** Enforced magic-byte sniffing (`RIFF..WAVE`, `ID3`/MPEG sync, ISO BMFF `ftyp`), stdlib WAV/M4A/CBR-MP3 duration checks, bounded `<= 25 MB + 1B` streaming reads, UUID-only ephemeral temp staging outside SQLite, immediate `scrub_text` + `parse_turns` + file deletion right after transcription (plus cleanup on delete/`failed_final`/24h TTL purge), and explicit S2 disclosure that Whisper does not perform speaker diarization.

### Challenge 8: Fake-Clock E2E Race & Free-Host Cold Starts
- **Problem:** Under Playwright `page.clock.install()`, advancing the fake clock by `5,100 ms` sometimes fired during route transition before `S3` mounted `useColdStartNotice`; and in production on free hosts (Render/Vercel), cold starts > 5 s and ephemeral restarts can surprise users.
- **How We Solved It:** Synchronized the E2E test on the outgoing `/api/runs/{id}` request + heading render before fast-forwarding; in production, shared `useColdStartNotice` calmly informs users after `5 s`, `mark_interrupted_runs` marks mid-flight runs `INTERRUPTED` (retryable) on container restart, and `scripts/check.sh` scans both the working tree and `git log -G` commit history for leaked keys.

---

## 8. Slide-by-Slide Presentation Blueprint (11 Slides · ~3–5 Minutes)

> **Presenter Tip:** Never quote unmeasured savings or live numbers not yet run. Mention `25.53 s` local `extract + cluster` baseline (`nvidia/nemotron-3.5-lightning-30b-a3b`), `78/78` backend tests, `14/14` Playwright E2E + Axe tests, and the rendered `out/demo.mp4` (`2:31`, `10.34 MB`) as verified facts — and explicitly note if `T-030` stopwatch trials are pending or filled in before presentation day.

| Slide | Title | Visual / Asset to Show | Key Talking Points (On Slide + Spoken) | Est. Time |
|---|---|---|---|---|
| **1** | **Title: VeriSynth** | VeriSynth Paper Trail logo + `s1_landing_1280.png` hero crop | *"Interview synthesis you can verify."* Turn 5–25 discovery transcripts + 1–3 hypotheses into a quote-verified brief using only free-tier/open-weight models and a mandatory human Review Gate. | 15 s |
| **2** | **Why We Built It & The Problem** | Contrast graphic: Generic Chatbot vs. VeriSynth | Founders run 10–20 calls and lose hours coding notes. General chatbots **paraphrase quotes**, **mix up speakers**, **invent counts**, and treat **polite compliments** (*"sounds cool"*) as validation. Paid tools like Dovetail target teams, not solo pre-seed founders. | 30 s |
| **3** | **Who It's For** | 3 Persona cards (Aisha, Dev, Judge) + Out-of-scope box | **Primary:** Aisha (solo pre-seed founder needing truth without a CLI). **Secondary:** Dev (technical co-founder wanting `.json`/`.md` + audit trail). **Evaluator:** Judge (1-click 12-interview benchmark, zero login). **Not for:** enterprise research teams. | 20 s |
| **4** | **Core Design Principle** | 3-box diagram: *LLMs Propose → Code Disposes → Humans Judge* | Free LLMs extract claims and group themes — **they never count and never print unverified quotes**. Python verifies substrings; SQL counts `DISTINCT participant_id`; founders lock the Review Gate. | 25 s |
| **5** | **How the Pipeline Works (Architecture)** | Mermaid / Excalidraw export from `architecture_diagram.md` | FastAPI + SQLite (WAL) + Next.js 15. Local pre-network PII scrub (`[EMAIL]`, `[PHONE]`, `[URL]`, `[ID]`, `[NAME]`) → 5-provider free failover (`Gemini -> Groq -> NVIDIA NIM -> OpenRouter -> Ollama`) → deterministic verifier → `awaiting_review` gate → re-verified brief. | 30 s |
| **6** | **UI Showcase: "Paper Trail" & Setup (`S1`–`S3`)** | `s1_landing_1280.png`, `s2_desktop_1280.png`, `s3_processing_1280.png` | Calm editorial paper aesthetic (`#FAF8F3`, `Source Serif 4`, `Inter`, `JetBrains Mono`, WCAG AA verified). Upfront 1–3 hypotheses prevent confirmation bias; drop/paste transcripts (or audio if Groq enabled); live Stepper + failover/cold-start transparency. | 25 s |
| **7** | **UI Showcase: The Founder Review Gate (`S4`)** | `s4_review_1280.png` + `s4_review_mobile_375.png` | **The centerpiece:** Hypothesis cards (`H2 Contradicted`, polite hypotheticals quarantined as `soft`), `CountBar` (`7/11`), `Weak signal` (`< 30%`), `Approve / Reject / Rename / Split / Merge`, `±300`-char context highlight, **Unverified tray**, `8s` Undo, and server-locked `Lock & generate brief` (`409 NOT_LOCKED` before lock). | 40 s |
| **8** | **UI Showcase: Decision Brief & Audit Log (`S5`–`S6`)** | `s5_brief_1280.png`, `s6_audit_1280.png` | Re-verified narrative (with deterministic template fallback), rejected-themes appendix, *"How this was verified"* note, `.md`/`.json`/Print exports, append-only Audit Log + CSV export, and 24-hour TTL / `Delete this run`. | 20 s |
| **9** | **Problems We Faced & How We Solved Them (Backend & AI)** | Code/metric callouts (`D-015`, `T-024`) | 1) **Nemotron hidden-thinking 43s timeouts & HTTP 410 retired model** → audited `/v1/models`, switched to `nemotron-3.5-lightning-30b-a3b`, set `enable_thinking=false`, 4-worker parallel extraction (`25.53 s` local `extract + cluster`, `12/12` OK). 2) **LLM quote/stat drift in prose** → `verify_brief_section` + single-section regen + template fallback. | 35 s |
| **10** | **Problems We Faced & How We Solved Them (Frontend & Ops)** | Axe `0 violations` + `next/font/local` fix | 3) **Vercel `next/font/google` build crash** → self-hosted `next/font/local` `.woff2`. 4) **WCAG AA green badge contrast fail (`4.39:1`)** → `--ink` text + colored icon (`>14:1`). 5) **S4 button wrapping, optimistic conflicts & copy drift** → `Button` `size="sm"`, `expected_version` + `Idempotency-Key`, pre-release audit sync. | 25 s |
| **11** | **Proof, Honest Limits & Next Steps** | Verification scorecard + `HUMAN_CHECKLIST.md` status | **Verified:** `78/78` pytest, `14/14` Playwright E2E + Axe, 12-interview benchmark parity with `expected_counts.json`, Vercel frontend live (`https://veri-synth-rolr.vercel.app/`), local demo video rendered (`out/demo.mp4`, `2:31`). **Honest limits:** English-only, heuristic regex PII scrub, no audio diarization (`K1`–`K12`). **Final steps before submission:** `T-001` console IDs, backend redeploy + live smoke test, `T-030` 2-person stopwatch trial, YouTube/Vimeo upload (`T-034`), Devpost submit (`T-035`). | 20 s |

---

## 9. Live Demo Cue Sheet (When Presenting Live or Recording `T-034`)

1. **Start on `/` (`S1`):** Show the Paper Trail layout and point out the `ReviewSpecimen` showing what a verified run produces.
2. **Click `Try the 12-interview benchmark`:** Show `S3` Processing (`Ingest -> Scrub -> Extract -> Verify -> Cluster`), pointing out local PII scrubbing and free-tier failover visibility.
3. **Land on `S4` Review Gate:**
   - Point to **Hypothesis `H2` (`Contradicted`)** and explain why `3` polite hypotheticals (`soft`) were excluded from support.
   - Click a strong theme (`7/11`) to show `QuoteBlock`s with `P01` and click **Jump to context** (`±300` chars).
   - Show a **Weak signal (`< 30%`)** badge (`2/11`) and the **Unverified tray** tab explaining why paraphrased/wrong-speaker claims are excluded from counts.
   - Perform real founder actions: **Approve**, **Reject** with a one-line note, **Merge** two themes, or trigger **Undo** within `8 s` to prove optimistic UI + audit trail.
4. **Click `Lock & generate brief` → `S5` Brief:** Show `"How this was verified"`, the rejected-themes appendix, and `.md`/`.json` downloads.
5. **Open `S6` Audit Log:** Show every action logged in order with before/after JSON summaries and CSV export.
6. **Close with Privacy:** Point to **Delete this run** (instant cascade delete) and the 24-hour TTL.

---

## 10. Source-of-Truth References Inside This Repo

- **Product & Personas:** [`PRD.md`](../planning/PRD.md), [`SCOPE.md`](../planning/SCOPE.md), [`USER_PERSONAS.md`](../planning/USER_PERSONAS.md), [`FEATURE_WHY_WHAT_HOW.md`](../design/FEATURE_WHY_WHAT_HOW.md)
- **Design & UI:** [`DESIGN_SYSTEM.md`](../design/DESIGN_SYSTEM.md), [`UI_UX_SPECIFICATION.md`](../design/UI_UX_SPECIFICATION.md), [`VALIDATION_RULES.md`](../design/VALIDATION_RULES.md)
- **Architecture & Decisions:** [`SYSTEM_ARCHITECTURE.md`](../architecture/SYSTEM_ARCHITECTURE.md), [`DATABASE_SCHEMA.md`](../architecture/DATABASE_SCHEMA.md), [`API_SPECIFICATION.md`](../architecture/API_SPECIFICATION.md), [`DECISIONS.md`](../project-management/DECISIONS.md)
- **Challenges, Limits & Delivery:** [`MEMORY.md`](../../MEMORY.md), [`CHANGELOG.md`](../../CHANGELOG.md), [`KNOWN_ISSUES.md`](../quality/KNOWN_ISSUES.md), [`DEMO_GUIDE.md`](DEMO_GUIDE.md), [`HUMAN_CHECKLIST.md`](HUMAN_CHECKLIST.md), [`docs/delivery/devpost/`](devpost/)
