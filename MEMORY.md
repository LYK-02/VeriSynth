# MEMORY

Task-by-task coding and engineering memory for developers and AI agents working on VeriSynth.
Newest entries first. Update this file **after every task** before asking to push to GitHub (`AGENTS.md`).

> [!NOTE]
> This file tracks **development task memory** (what was done, why, how, when, and verification results).
> For VeriSynth's **application runtime memory** specification (SQLite per-run data), see [docs/memory/MEMORY_SYSTEM.md](docs/memory/MEMORY_SYSTEM.md).

## Rules
1. Add one entry at the top (below the template) after completing or pausing any task.
2. Always include an explicit timestamp with timezone (`YYYY-MM-DD HH:MM TZ`).
3. Only record verified facts: exact files changed, commands actually run, and observed results.
4. **Never** write secrets, API keys, `.env` values, raw interview transcripts, prompts/completions, or PII here.

## Entry template
```markdown
## YYYY-MM-DD HH:MM TZ — <Task ID or short title>
- **Status:** done | in-progress | blocked
- **Who / Tool:** <teammate / AI agent + human-readable model name>
- **What:** <what was built or changed; exact file paths>
- **Why:** <goal, problem solved, or decision ID (e.g. D-007)>
- **How:** <implementation approach, architecture choices, constraints>
- **Verification:** <commands/tests/checks run and real output, or "not run" + reason>
- **Gotchas / Next:** <open questions, edge cases, what the next session should know>
```

---

## 2026-12-01 10:29 IST (+0530) — Add always-on `MEMORY.md` rule in `.agents/rules/`
- **Status:** done
- **Who / Tool:** Antigravity coding agent (`gravitas`, `code-review-excellence`)
- **What:** Added `.agents/rules/memory.md` (`trigger: always_on`), cross-referenced it in `AGENTS.md` and `.agents/rules/skill-orchestrator.md`, and updated `CHANGELOG.md` and `graphify-out/`.
- **Why:** Ensure every coding/debugging session running under `.agents/rules/` automatically reads `MEMORY.md` before starting and prepends a verified, secret-free newest-first entry after finishing or pausing any task.
- **How:** Followed the `trigger: always_on` markdown format used by `.agents/rules/gravitas.md`, `.agents/rules/graphify.md`, and `.agents/rules/skill-orchestrator.md`, mirroring `MEMORY.md`'s existing template, privacy rules, accompanying doc/tracker updates, and granular commit policy.
- **Verification:** Ran `./scripts/check.sh` (secret hygiene clean, fixtures OK, ruff clean, black clean, 55/55 pytest tests passed) and `graphify update .`.
- **Gotchas / Next:** Remember `AGENTS.md` still requires asking the user before `git push` to GitHub (`origin`). Ready for **T-024** or **T-025**.

## 2026-12-01 10:25 IST (+0530) — Fix NVIDIA NIM Timeout, Model Selection (`nemotron-3.5-lightning-30b-a3b`), & Parallel Extraction
- **Status:** done
- **Who / Tool:** Antigravity coding agent (`gravitas`, `debugger`, `ai-engineer`, `backend-architect`, `error-handling-patterns`, `llm-evaluation`, `prompt-engineering-patterns`, `test-automator`, `code-review-excellence`)
- **What:** Raised `DEFAULT_TIMEOUT_SECONDS` (`30.0` → `90.0`) and added thread-safe `MockProvider` locking in `src/backend/llm/base.py`; updated `NvidiaProvider._build_payload` in `src/backend/llm/nvidia.py` to send `chat_template_kwargs: {"enable_thinking": false}` for `nvidia/nemotron-3*` models; added `ProviderRouter.db_lock` synchronizing shared SQLite writes in `src/backend/llm/router.py`; parallelized `run_extract_stage` (`MAX_EXTRACT_WORKERS = 4`) via `ThreadPoolExecutor` + `_persist_chunk_result` under `router.db_lock` in `src/backend/pipeline/extract.py`; normalized `"null"` literal strings, `<think>` prefixes, inline markdown fences, and cluster length clipping in `src/backend/llm/schemas.py`; set `.env` `MODEL_NVIDIA=nvidia/nemotron-3.5-lightning-30b-a3b` after live `/v1/models` check; added tests in `tests/backend/test_extract.py` and `tests/backend/test_router.py`; updated `DECISIONS.md` (`D-015`, `D-007`, `D-014`), `INTEGRATION_SPEC.md`, `PERFORMANCE_BUDGET.md`, `CHANGELOG.md`, and `graphify-out/`.
- **Why:** User's `.env` configured `nvidia/nemotron-3.5-super-vl-120b-a12b`, which defaults to hidden reasoning mode (~6,766 completion tokens, ~43s per interview chunk) and failed the 30s timeout (`PROVIDER_UNAVAILABLE`), while candidate `nvidia/llama-3.1-nemotron-70b-instruct` returned HTTP 410 and sequential 11-interview extraction exceeded A1's 4-minute budget.
- **How:** Audited all `30` live models returned by NVIDIA `GET /v1/models` and benchmarked fast candidates (`bolt-e4b`, `poolside/laguna-xs-2.1`, `lightning-30b-a3b`, `super-vl-120b-a12b`) end-to-end against the 12-interview benchmark. Enabling `chat_template_kwargs: {"enable_thinking": false}` on `nvidia/nemotron-3*` dropped `nvidia/nemotron-3.5-lightning-30b-a3b` chunk latency to ~2.4s–4.4s and total 12-interview pipeline latency (with 4-worker parallel extraction + thread-safe SQLite locks) to `25.53s` via FastAPI (`12/12` calls OK, `0` retries).
- **Verification:** Ran `./scripts/check.sh` (`55 passed`, ruff clean, black clean, secret hygiene clean, fixtures clean), live FastAPI end-to-end run (`GET /api/health`, `POST /api/demo/benchmark`, polling `GET /api/runs/{id}` -> `awaiting_review` in `25.53s`, `GET /review`, `GET /usage`, `DELETE /api/runs/{id}` `204`), and `graphify update .`.
- **Gotchas / Next:** `.env` remains git-ignored (local `MODEL_NVIDIA=nvidia/nemotron-3.5-lightning-30b-a3b`); `.env.example` stays blank per `AGENTS.md`. Notice `test_in_process_worker_enforces_max_3_concurrent_runs` still passes with bounded `MAX_EXTRACT_WORKERS=4`. Next feature tasks per `TASK_TRACKER.md`: **T-024** (Brief generation + re-verification) and **T-025** (S5 Brief + S6 Audit UI); human `T-001` console terms screenshot for `build.nvidia.com` / Gemini / Groq / OpenRouter still open.

## 2026-11-30 23:14 IST (+0530) — T-023: S4 Review Gate UI
- **Status:** done
- **Who / Tool:** Antigravity coding agent (`gravitas`, `frontend-developer`, `frontend-security-coder`, `error-handling-patterns`, `unslop`, `debugger`, `test-automator`, `code-review-excellence`)
- **What:** Implemented `/runs/[id]/review` (`src/frontend/app/runs/[id]/review/page.tsx`) and modular components under `src/frontend/components/review/` (`HypothesisAuditSection.tsx`, `ThemeRow.tsx`, `EvidencePanel.tsx`, `MergeThemesModal.tsx`, `SplitThemeDrawer.tsx`, `ShortcutsModal.tsx`, `index.ts`); extended `AppShell.tsx` (`wide`), `Toast.tsx` (`aboveStickyBar`), `QuoteBlock.tsx` (plain-text React `<mark>` highlighting on `±300`-char `context`), and `src/frontend/lib/{types,copy,validation,api}.ts` (full `/review`, `/decision`, `/merge`, `/split`, `PATCH /themes/{tid}`, `/lock` contracts with `Idempotency-Key`); added `tests/e2e/review_gate.spec.ts`; updated `TASK_TRACKER.md` (`T-023` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Deliver the core human-in-the-loop Review Gate enforcing server-side lock readiness (`0 undecided`), evidence inspection by participant, inline/modal/drawer review edits, optimistic updates with compensating Undo, conflict handling, keyboard completion, and responsive mobile/tablet flows.
- **How:** Used `swr` without background polling (`revalidateOnFocus: true`), optimistic overlays rolled back on error (`VERSION_CONFLICT` triggers `mutate()` + toast `"Updated elsewhere — refreshed"`), `inFlightRef` Set blocking rapid double-click duplicate mutations, 8s compensating Undo toast holding returned server `version` + `previousTitle`, one-time URL `?theme=` hydration (`didInitThemeRef`) + `popstate` listener so Next.js `useSearchParams()` doesn't race keyboard `ArrowUp/Down`, HTML5 drag + `<select>` accessible claim moves in `SplitThemeDrawer`, and dedicated tablet drawer / mobile full-screen evidence dialog with sticky bottom bar and `aboveStickyBar` toast clearance.
- **Verification:** Ran `prettier --write` & `--check` clean, `npm --prefix src/frontend run typecheck` (`0`), `next lint` (`No ESLint warnings or errors`), zero hard-coded hex check (`NO_HEX_IN_COMPONENTS_OR_APP`), `next build` (`6/6` routes, `/runs/[id]/review` First Load JS `132 kB <= 200 kB`), `npm --prefix src/frontend run test:e2e` (`6 passed (13.2s)`, `0` Axe violations across S2/S3 and S4 desktop/tablet/mobile, zero `375px` horizontal overflow, inspected `1280px`/`768px`/`375px` screenshots), `./scripts/check.sh` (`51 passed`), and `graphify update .`.
- **Gotchas / Next:** `TASK_TRACKER.md` is now `13/24` (`54%`; Owner `B` `4/7`). Locking transitions to `/runs/[id]/brief` (`T-025`), so **T-024** (Brief generation + re-verification + templates fallback, `(A)`) and **T-025** (S5 Brief + S6 Audit UI, `(B)`) are next per `00_START_HERE.md`.

## 2026-11-30 22:52 IST (+0530) — Automatic `.agents` Skill Orchestrator & Progress Snapshot
- **Status:** done
- **Who / Tool:** Antigravity coding agent (`gravitas`, `architecture-patterns`, `code-review-excellence`)
- **What:** Added always-on `.agents/rules/skill-orchestrator.md` (`trigger: always_on`) and `.agents/skills/skill-orchestrator/SKILL.md` mapping all 32 pre-existing skills in `.agents/skills/` and remaining `TASK_TRACKER.md` tasks (`T-023..T-035`) to domain triggers and project guardrails; updated `AGENTS.md`, `docs/development/agent-prompts/00_START_HERE.md`, and `CHANGELOG.md`.
- **Why:** Ensure every relevant skill from `.agents/skills/` is automatically identified and loaded per task without manual reminders while preserving `AGENTS.md`, `DESIGN_SYSTEM.md`, and `DECISIONS.md` (`D-001` no LangChain, `D-002` SQLite, `D-009` light mode) precedence.
- **How:** Audited all 32 skill directories in `.agents/skills/`, built a compact `always_on` routing table in `.agents/rules/skill-orchestrator.md` plus a detailed task-by-task matrix in `.agents/skills/skill-orchestrator/SKILL.md`, and verified 100% coverage of all 32 existing skills programmatically.
- **Verification:** Verified all 32 skills present in `skill-orchestrator/SKILL.md` (`32/32 covered`), `./scripts/check.sh` passed (`51 passed`), and `graphify update .` updated. Project status per `TASK_TRACKER.md`: `12/24` tasks done (`50%`; Owner `A` `9/12`, Owner `B` `3/7` with `T-023, T-025, T-032, T-033` next, Shared `A+B` `0/5`).
- **Gotchas / Next:** Ready to start remaining Owner B + pipeline tasks cleanly one task per slice (`T-023` Review Gate UI next, then `T-024`, `T-025`, `T-026`, `T-032`, `T-033` plus human `A+B` tasks).

## 2026-11-30 22:46 IST (+0530) — Frontend Polish (`unslop` + `.agents` task-matched skills)
- **Status:** done
- **Who / Tool:** Antigravity coding agent (`gravitas`, `unslop`, `frontend-developer`, `frontend-security-coder`, `code-review-excellence`, `test-automator`)
- **What:** Polished `src/frontend/` without altering `DESIGN_SYSTEM.md` tokens/fonts/radii: updated `AppShell.tsx` (hide redundant `Use my interviews` nav on `/new` & `/runs/*`, add `rel="noopener noreferrer"`, uniform `16px` `strokeWidth={1.5}`), `lib/api.ts` (`encodeURIComponent` on `runId`/`interviewId` segments), `lib/copy.ts` (stripped ellipses/periods, fixed mobile-clipped placeholder `"Optional, e.g. P01"`), `components/ui/{Button,Badge,Banner,Stepper,Modal,Toast}.tsx` (`strokeWidth={1.5}` 16px icons, explicit transition list + subtle press state), `app/new/page.tsx` (`<textarea rows={2}>` for wrapping hypotheses on 375px mobile, compact mobile interview rows, `tabular-nums`), `app/runs/[id]/processing/page.tsx` (static `--rule` skeleton blocks instead of `animate-pulse`), and added S3 Axe check in `tests/e2e/new_run_and_processing.spec.ts`. Updated `CHANGELOG.md` and `graphify-out/`.
- **Why:** Fix real mobile clipping, redundant header chrome, icon/motion inconsistencies, copy ellipses, and URL path-encoding gaps discovered by applying `.agents` frontend/security/unslop skills before starting `T-023`.
- **How:** Audited code and `1280px`/`375px` screenshots first (`unslop` Light Slop / Polish mode), presented the 5-line Direction, received confirmation (`1`), applied scoped edits keeping all `DESIGN_SYSTEM.md` tokens intact, rebuilt, and visually verified updated screenshots.
- **Verification:** `prettier --write` clean; `npm --prefix src/frontend run typecheck` (`0`); `next lint` (`No ESLint warnings or errors`); zero hard-coded hex (`NO_HEX_IN_COMPONENTS_OR_APP`); `next build` (`6/6` static pages, First Load JS `113-122 kB`); `npm --prefix src/frontend run test:e2e` (`3 passed (12.5s)`, `0` Axe violations on both S2 and S3, zero 375px horizontal overflow, inspected all 4 updated screenshots); `./scripts/check.sh` and `graphify update .` clean.
- **Gotchas / Next:** Ready to build **T-023** (`/runs/[id]/review` S4 Review Gate UI) applying `gravitas`, `frontend-developer`, `frontend-security-coder`, `code-review-excellence`, `test-automator`, and `unslop` from the start.

## 2026-11-30 22:35 IST (+0530) — Project skill install: unslop
- **Status:** done
- **Who / Tool:** Antigravity coding agent + developer
- **What:** Installed `unslop` (`https://github.com/heydamir/unslop`, commit `620163eedb3529d9cd23a3994ed8d287d06f760d`, CC-BY-4.0) into `.agents/skills/unslop/` (`SKILL.md`, `agents/openai.yaml`, `references/`, `scripts/{snapshot,story,story-path}.mjs`); updated `CHANGELOG.md` and `MEMORY.md`.
- **Why:** Make the `unslop` UI polish skill discoverable inside the VeriSynth workspace (`.agents/skills/*/SKILL.md` project discovery root per `agy-customizations`) without modifying `~/.gemini/config/skills/` globally.
- **How:** Cloned `heydamir/unslop` cleanly to `/tmp/unslop`, verified `SKILL.md` metadata/attribution and helper scripts, copied `skills/unslop/` into `.agents/skills/unslop/`, verified syntax of all three `.mjs` scripts, and removed the temporary clone (`/tmp/unslop`). Note `.graphifyignore` already excludes `.agents/skills/`.
- **Verification:** `find /home/laik/VeriSynth/.agents/skills/unslop -type f` listed all 16 installed files; `node --check` passed on `snapshot.mjs`, `story.mjs`, and `story-path.mjs`; `./scripts/check.sh` passed after final edits.
- **Gotchas / Next:** When invoking `unslop` on VeriSynth screens, `DESIGN_SYSTEM.md` remains source of truth per `AGENTS.md` (colors, fonts, spacing, radii, and component styles may not be changed without `DECISIONS.md`). Installed project-local only (not `~/.gemini/config/skills/`). `skills-lock.json` was left untouched (`computedHash` uses upstream CLI hash format).

## 2026-11-30 22:25 IST (+0530) — T-017 / T-022: Frontend Paper Trail foundation, S2 New Run & S3 Processing
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner B)
- **What:** Scaffolded Next.js 15 App Router frontend in `src/frontend/` (`styles/tokens.css`, `styles/globals.css`, `tailwind.config.ts`, `lib/{types,copy,validation,api}.ts`, `components/{AppShell,ResponsibleAiModal}.tsx`, `components/ui/{Button,Badge,Card,CountBar,QuoteBlock,Banner,Stepper,Modal,Toast}.tsx`, `app/{layout,page,new/page,expired/page,runs/[id]/processing/page}.tsx`, `playwright.config.ts`) and `tests/e2e/new_run_and_processing.spec.ts`; updated `DECISIONS.md` (`D-010`: SWR), `DEPENDENCIES.md` (pinned frontend versions), `TASK_TRACKER.md` (`T-017` ☑, `T-022` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Establish the "Paper Trail" design-system foundation and deliver accessible S2 New Run creation and S3 Processing flows without building S4 Review Gate yet.
- **How:** Mapped Tailwind strictly to CSS custom properties in `tokens.css` (zero hard-coded hex values anywhere in components/pages/lib) and loaded `Source Serif 4`, `Inter`, and `JetBrains Mono` via `next/font/google`. Axe audit on S2 flagged `#2E7D5B` text on `#EAF2EF` tint at `4.39:1` contrast, so `Badge` and `AppShell` verified/rejected pills use high-contrast `--ink` text on tinted surfaces with semantic colored icons (`>14:1` contrast). Used `swr` (`D-010`) on S3 for 2s->4s adaptive polling, `?t=` token capture to `sessionStorage` + URL strip, failover/retry/cold-start banners, and auto-redirect to `/runs/[id]/review`.
- **Verification:** Ran `tsc --noEmit` (0 errors), `next lint` (0 warnings/errors), `next build` (6/6 routes built, First Load JS `113-122 kB` <= 200 kB budget), `prettier --write`, hex-grepping check (`NO_HEX_IN_COMPONENTS_OR_APP`), `./scripts/check.sh` (51/51 backend tests pass), and `npm --prefix src/frontend run test:e2e` (3/3 Playwright tests pass in Chromium, `0` axe-core violations on S2, verified `1280px` desktop & `375px` mobile screenshots without horizontal overflow).
- **Gotchas / Next:** `next build` requires outbound network for `next/font/google` (completed cleanly outside sandbox); S1 landing page (`app/page.tsx`) currently has minimal hero + demo/new links (full S1 layout is `T-032`), and `/runs/[id]/review` (S4) is next per `00_START_HERE.md` (`T-023`).

## 2026-11-30 21:55 IST (+0530) — T-021: FastAPI Review Gate APIs, security controls, and atomic decisions
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A)
- **What:** Added `src/backend/security/` (`tokens.py`, `ratelimit.py`, `validation.py`), `src/backend/api/` (`deps.py`, `health.py`, `runs.py`, `interviews.py`, `review.py`, `brief.py`, `demo.py`), `src/backend/main.py`, atomic review/decision/merge/split/rename/lock helpers in `src/backend/db/repositories.py`, and `tests/backend/test_api.py`; updated `TASK_TRACKER.md` (`T-021` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Expose all 18 endpoints from `API_SPECIFICATION.md` with server-enforced Review Gate invariants, constant-time token verification (`RUN_NOT_FOUND` on wrong token), optimistic concurrency (`VERSION_CONFLICT`), atomic single-transaction decision logging, 60s idempotency, rate limits, CORS, and security headers ahead of frontend UI work (`T-017`/`T-022`/`T-023`).
- **How:** Implemented custom sliding-window `SlidingWindowRateLimiter` (120/min read, 20/min write, 10/hr create) without new dependencies, 128-bit `secrets.token_urlsafe(16)` tokens hashed with SHA-256 + `hmac.compare_digest`, 60s in-memory `IdempotencyStore` scoped by `(run_id, method, path, key)`, lifespan startup (`init_db`, `mark_interrupted_runs`, 30-min periodic `purge_expired_runs`), atomic `decide_theme_atomic`/`merge_themes_atomic`/`split_theme_atomic`/`rename_theme_atomic`/`lock_run_atomic` in `repositories.py` writing immutable `decisions` rows inside the same `transaction(conn)`, `UNDECIDED_THEMES` and `NOT_LOCKED` server gates, deterministic SQL-backed `/brief` stub (until `T-024`), and FastAPI `Annotated` dependencies (`ruff` `B008` clean).
- **Verification:** Ran `.venv/bin/black`, `./scripts/check.sh`, and `.venv/bin/pytest -v` — secret hygiene passed, `check_fixtures.py` passed (`FIXTURES OK`), `ruff check` passed, `black --check` passed (`49 files would be left unchanged`), and all 51 pytest tests passed in 3.72s (including happy + error paths across all 18 endpoints, multipart PII upload, `RUN_EXPIRED`/`RUN_NOT_FOUND`, `UNDECIDED_THEMES`, `NOT_LOCKED`, `VERSION_CONFLICT`, `MERGE_INVALID`, `SPLIT_INVALID`, `THEME_NOT_ACTIVE`, idempotent repeat, `undo` compensating audit row, `429 RATE_LIMITED`, `demo/benchmark`, and cascade delete leaving 0 child rows).
- **Gotchas / Next:** `GET /api/runs/{id}/brief` serves a deterministic SQL-only stub until `T-024` (`src/backend/pipeline/brief.py` + `llm/prompts/brief.md` + quote/number re-verification). Next task per `00_START_HERE.md` is frontend `T-017`/`T-022` (`src/frontend/` design tokens, base UI components, S2 New Run, and S3 Processing).

## 2026-11-30 21:40 IST (+0530) — T-020: Theme clustering, SQL recount, hypothesis audit, and resumable pipeline worker
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A)
- **What:** Added `src/backend/llm/prompts/cluster.md`, `src/backend/pipeline/cluster.py`, `src/backend/pipeline/audit.py`, `src/backend/pipeline/runner.py` (`run_pipeline`, `PipelineWorker`, `mark_interrupted_runs`), `list_verified_ready_claims` / `count_claims_by_verification` / `list_themes` / `delete_themes_for_run` in `src/backend/db/repositories.py`, and `tests/backend/test_cluster.py` + `tests/backend/test_runner.py`; updated `TASK_TRACKER.md` (`T-020` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Wire the complete LLM-proposes / code-disposes clustering stage, SQL participant recount, rule-based hypothesis audit, and fault-tolerant pipeline state persistence ahead of `T-021` review/decision APIs.
- **How:** `cluster.py` projects verified claims strictly as `(claim_id, type, summary, participant_id)` inside untrusted delimiters (zero quotes, raw text, or pre-computed counts), strips unknown/hallucinated `claim_id`s, deduplicates cross-theme assignments so every verified ready claim belongs to exactly one active theme, routes orphans into `"Unthemed"`, and recounts in SQL (`repositories.count_theme_participants`). `audit.py` wraps SQL theme recount + deterministic `repositories.audit_hypotheses`. `runner.py` advances persisted `runs.state` across `ingesting → scrubbing → [transcribing] → extracting → verifying → clustering → awaiting_review`, preserves prior-stage rows on failure/interruption (`mark_interrupted_runs` -> `INTERRUPTED`) so retries resume at the failed stage without re-extracting, and `PipelineWorker` bounds active execution to `max_concurrent=3` in-process threads with per-worker SQLite connections.
- **Verification:** Ran `./scripts/check.sh` and `.venv/bin/pytest -v` — secret hygiene passed, `check_fixtures.py` passed (`FIXTURES OK`), `ruff check` passed, `black --check` passed (`35 files would be left unchanged`), and all 47 pytest tests passed in 1.11s (including benchmark end-to-end assertions matching `expected_counts.json`, planted fake rejection, resume after `cluster` outage and simulated restart `INTERRUPTED`, and 5-run `PipelineWorker` peak concurrency = 3).
- **Gotchas / Next:** Pending audio `transcribe` execution inside `runner.py` raises `NOT_READY` when triggered before `T-031`; text-only runs skip `transcribe` automatically. Next task per `00_START_HERE.md` is `T-021` (`src/backend/api/` FastAPI endpoints + rate limits + idempotency + optimistic concurrency + review/lock/audit/health).

## 2026-11-30 21:29 IST (+0530) — T-015: Deterministic quote verification stage
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A)
- **What:** Added `src/backend/pipeline/verify.py` (`VerifyResult`, `VerifyStageResult`, `count_words`, `verify_claim`, `run_verify_stage`) and `tests/backend/test_verify.py` (13 tests); updated `TASK_TRACKER.md` (`T-015` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Enforce VeriSynth's core guardrail that no unverified or hallucinated quote reaches counts, Review Gate themes, or briefs — purely in deterministic Python with zero LLM calls and exact character offsets in `scrubbed_text`.
- **How:** `verify_claim` normalizes candidate quotes (`normalize_quote`) and enforces `5..60` whitespace words (`too_short` / `too_long`), checks `participant_id` against `interview_participant_id` if provided, permits only `"interviewee"` turns when speaker labels exist (or `"unknown"` only when all turns lack labels), and searches turn-by-turn with `normalize_with_map` so quotes spanning two turns always fail (`not_found`), interviewer/non-interviewee matches return `wrong_speaker`, and verified matches map exact `[start_char, end_char)` offsets into `scrubbed_text`. `run_verify_stage` runs purely over stored claims/interviews inside `transaction(conn)`, persists results via `repositories.update_claim_verification`, and logs a summary row in `run_events` without logging transcript text.
- **Verification:** Ran `./scripts/check.sh` and `.venv/bin/pytest -v` — secret hygiene passed, `check_fixtures.py` passed, `ruff check` passed, `black --check` passed (`30 files would be left unchanged`), and all 40 pytest tests passed in 0.53s (13 new verification tests including `expected_counts.json` seeded quote checks and 100% planted-fake rejection).
- **Gotchas / Next:** Verification contains zero counting logic (SQL participant counting lives in `src/backend/db/repositories.py`). Next backend task is `T-020` (`cluster.py` + recount + hypothesis rules), or `T-017` (frontend design tokens + base components).

## 2026-11-30 05:47 IST (+0530) — T-014: Claim extraction stage and prompt
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A)
- **What:** Added `src/backend/llm/prompts/extract.md`, `src/backend/pipeline/extract.py` (`run_extract_stage`, `build_extract_user_prompt`, `resolve_hypothesis_id`, `load_extract_prompt`), `list_turns` and `delete_claims_for_run` in `src/backend/db/repositories.py`, and `tests/backend/test_extract.py`; updated `TASK_TRACKER.md` (`T-014` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Extract verbatim unverified claims (`verified=0`) per chunked interview turn without counting, enforcing anti-prompt-injection delimiters, participant validation, and idempotent stage re-runs ahead of `T-015` verification.
- **How:** `extract.md` marks `<<<BEGIN_TRANSCRIPT_DATA>>>` as untrusted data, forbids counting/paraphrasing, and distinguishes `polite_hypothetical` from `paid_signal`. `run_extract_stage` deletes prior `claims` for `run_id`, skips non-`ready` (`too_short`) interviews, chunks turns with `chunk_turns`, drops claims whose `participant_id != pid`, maps valid `hypothesis_ref` (`h1`/idx/UUID) safely to `hypotheses.id` (or `None`), logs chunk errors in `run_events` if a chunk fails after repair retries, and inserts claims with `verified=0`.
- **Verification:** Ran `./scripts/check.sh` and `.venv/bin/pytest -v` — `check_fixtures.py` passed, secret scan passed, `ruff check` passed, `black --check` (`28 files would be left unchanged`), and all 27 tests passed in 0.71s (including 3 new `MockProvider` tests in `test_extract.py`).
- **Gotchas / Next:** Verification (`start_char`, `end_char`, `verified=1`, `verify_reason`) is intentionally deferred to the next task (`T-015`: `src/backend/pipeline/verify.py` + `tests/backend/test_verify.py` incl. planted fake quote).

## 2026-11-30 05:40 IST (+0530) — T-016: 12-interview synthetic benchmark fixtures and ground truth
- **Status:** done
- **Who / Tool:** Antigravity coding agent (following `00_START_HERE.md` plan order before `T-014`)
- **What:** Created `tests/fixtures/hypotheses.json`, `tests/fixtures/benchmark/P01.txt`..`P12.txt`, `tests/fixtures/expected_counts.json`, and `tests/fixtures/check_fixtures.py`; updated `TASK_TRACKER.md` (`T-016` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Provide a deterministic synthetic B2B benchmark pack (invoices/PO approvals) with ground-truth counts and verdicts ahead of `T-014` (`extract.py`), `T-015` (`verify.py`), `T-020` (`cluster.py`), and `T-030` (stopwatch trial).
- **How:** Authored 11 ready interviews (`P01..P11`, 261–352 words each) + 1 `too_short` interview (`P12`, 67 words -> `N = 11`). Seeded 4 themes (`7/11`, `5/11`, `4/11`, and weak-signal `2/11`), `P01` repeating the Theme 1 pain 3 times, 3 polite false signals (`P04`, `P09`, `P10` -> `h2` stays `contradicted` instead of `mixed`), `h1` `supported` (`7/11`), `h3` `insufficient` (`S=1, C=1, soft=1`), and a similar-name speaker trap (`Sam T.` in `P04`, `Sam K.` in `P09`, plus leading `Interviewer:` OCR question in `P06`). `check_fixtures.py` checks exact substring turns, 5–60 word quote bounds, word counts, zero PII patterns, and `compute_hypothesis_verdict` parity.
- **Verification:** Ran `.venv/bin/python tests/fixtures/check_fixtures.py` (`FIXTURES OK: {"ready_count": 11, "themes": 4, ...}`), `./scripts/check.sh` (secret scan, fixture check, ruff, black, 24/24 pytest tests passed), and `graphify update .`.
- **Gotchas / Next:** Remember `P12.txt` is excluded from `ready_interview_count` (`N=11`). Next task in `00_START_HERE.md` plan order: `T-014` (`src/backend/pipeline/extract.py` + `src/backend/llm/prompts/extract.md`).

## 2026-11-30 05:28 IST (+0530) — T-013 (+ NVIDIA NIM): Provider router, env config, structured logging, and mocked failover tests
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A)
- **What:** Implemented `src/backend/config.py`, `src/backend/util/logging.py`, `src/backend/llm/__init__.py`, `src/backend/llm/schemas.py`, `src/backend/llm/base.py` (`Provider`, `OpenAICompatibleProvider`, `MockProvider`), `gemini.py`, `groq.py` (`GroqTokenBucket` + Whisper `transcribe`), `nvidia.py` (`NvidiaRateLimiter`), `openrouter.py`, `ollama.py`, `router.py` (`ProviderRouter`), and `tests/backend/test_router.py`; updated `INTEGRATION_SPEC.md`, `DEMO_GUIDE.md`, `OBSERVABILITY.md`, `DECISIONS.md` (`D-004`), `TASK_TRACKER.md` (`T-013` ☑), `CHANGELOG.md`, and `graphify-out/`.
- **Why:** Provide free-tier-only LLM failover (`Gemini -> Groq -> NVIDIA -> OpenRouter -> Ollama`), startup env validation, cooldown/backoff/JSON-repair handling, client-side rate limiting, and `llm_usage`/`run_events` observability without hard-coded model IDs or secret leakage.
- **How:** Extracted OpenAI-compatible `/chat/completions` logic into `OpenAICompatibleProvider` in `base.py` so `groq.py`, `nvidia.py`, and `openrouter.py` share one HTTP/error-mapping path; Gemini uses `x-goog-api-key` header (never URL query params). `NvidiaProvider` relies on prompt JSON + Pydantic validation/max-2 repair retries (no `response_format`) and enforces `NVIDIA_RPM_LIMIT` (default 30) via injectable clock/sleep sliding window. `ProviderRouter` keeps a lock-guarded cooldown map, retries 5xx/timeouts once after 1 s, logs only redacted structured JSON and DB `llm_usage`/`run_events` metadata, and raises `PROVIDER_UNAVAILABLE` if all fail.
- **Verification:** Ran `./scripts/check.sh` and `.venv/bin/pytest -v` — secret hygiene scan passed, `ruff check` passed, `black --check` (`25 files would be left unchanged`), and all 24 backend tests passed (`8` in `test_counts.py`, `8` in `test_scrub.py`, `8` in `test_router.py` mocked with `respx`). Live provider calls (including NVIDIA NIM `/chat/completions` and `/v1/models`) and `GET /api/health` router wiring (deferred to `T-021`) were NOT run here.
- **Gotchas / Next:** `src/backend/api/` (`GET /api/health`) does not exist yet — wire `settings.provider_health_flags()` (already returning `nvidia: bool`) in `T-021`. Human still needs to verify free model IDs and terms in provider consoles (`T-001` / `D-007` and `D-014`). Next backend task in order: `T-016` (12-interview benchmark fixtures) then `T-014` (`extract.py` + `prompts/extract.md`).

## 2026-11-30 05:19 IST (+0530) — Add NVIDIA NIM env variables to `.env.example`, `.env`, and docs
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Added `NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `MODEL_NVIDIA`, and `NVIDIA_RPM_LIMIT` to `.env.example` (names only, no values), appended them to git-ignored `.env` (with defaults `NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1` and `NVIDIA_RPM_LIMIT=30`), and documented them in `docs/development/ENVIRONMENT.md`, `docs/project-management/DECISIONS.md` (`D-014`), and `CHANGELOG.md`.
- **Why:** Prepare environment configuration and documentation-first `DECISIONS.md` tracking (`D-014`) before implementing the provider router (`T-013`) with NVIDIA NIM support.
- **How:** Read `.env` key names only (never reading or printing existing secret values), appended only missing `NVIDIA_*` entries to `.env`, and left `.env.example` blank-valued per `AGENTS.md`.
- **Verification:** Ran `./scripts/check.sh` (secret scan passed, ruff passed, black passed, 16/16 pytest tests passed), verified `.env` stays ignored in `git status --short`, and confirmed all 4 `NVIDIA_*` variable names exist in both `.env.example` and `.env`.
- **Gotchas / Next:** `D-014` remains open until the user verifies NVIDIA NIM free-tier terms, data-use policy, RPM limits, and exact Nemotron model ID via `/v1/models`. `src/backend/llm/` (`T-013`) and `src/backend/api/` (`T-021`) are not implemented yet.

## 2026-11-30 05:13 IST (+0530) — T-011/T-012: Ingest, speaker turn parsing, PII scrub, normalize, and chunking
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A)
- **What:** Implemented `src/backend/util/__init__.py`, `src/backend/util/normalize.py`, `src/backend/util/chunking.py`, `src/backend/pipeline/__init__.py`, `src/backend/pipeline/scrub.py`, `src/backend/pipeline/ingest.py`, and `tests/backend/test_scrub.py`; updated `TASK_TRACKER.md` (`T-011`, `T-012` ☑), `CHANGELOG.md`, and ran `graphify update .`.
- **Why:** Provide local pre-network PII scrubbing (`T5`), validated text/VTT/markdown/paste ingestion with speaker-turn offsets, position-mapped normalization for T-015 verification, and turn-preserving `<= 2500`-token chunking for extraction (`T-014`).
- **How:** Scrubs URLs, emails, phones, 6+ digit/SSN IDs, and case-insensitive whole-word user names outside protected speaker prefixes (`Interviewer:`, `Participant:`, `Q:`, `A:`, `P01:`) and `P\d{2}` IDs before turn parsing, so every `ParsedTurn` stores exact `[start_char, end_char)` offsets into `scrubbed_text`. `normalize_with_map` tracks per-char `(start, end)` spans across NFKC, quote/dash folding, lowercasing, and whitespace collapsing; `chunk_turns` uses `ceil(words * 1.35)` tokens and splits only if a single turn exceeds `max_tokens`. Duplicate detection hashes normalized `scrubbed_text` via SHA-256 without altering `schema.sql`.
- **Verification:** Ran `./scripts/check.sh` and `.venv/bin/pytest -v` — secret hygiene scan passed, `ruff check` passed, `black --check` (`13 files would be left unchanged`), and all 16 tests passed in 0.21s (`8` in `test_counts.py` + `8` in `test_scrub.py`).
- **Gotchas / Next:** When `<v Sarah>` appears in a VTT file with `"Sarah"` in `names_to_scrub`, `scrub_text` replaces `Sarah` with `[NAME]` for privacy; `parse_turns` still maps `<v [NAME]>` to `interviewee` when an interviewer role exists in the transcript. Next recommended tasks: `T-013` (provider router + mocked-429 test) and `T-016` (12-interview benchmark fixtures + `expected_counts.json`).

## 2026-11-30 05:05 IST (+0530) — Build VeriSynth knowledge graph (`graphify-out/`)
- **Status:** done
- **Who / Tool:** Antigravity coding agent + 4 parallel `graphify-extractor` subagents
- **What:** Added `.graphifyignore` (excluding `.agents/skills/` and `skills-lock.json`), built the project knowledge graph in `graphify-out/` (`GRAPH_REPORT.md`, `graph.json`, `graph.html`, `manifest.json`, `cost.json`), updated `.gitignore` for local graphify runtime files, and logged in `CHANGELOG.md`.
- **Why:** Provide a persistent, queryable architecture and doc-to-code knowledge graph (per `.agents/rules/graphify.md`) focused strictly on VeriSynth files rather than third-party skill manuals.
- **How:** Ran `graphify.detect` (77 project files: 9 code, 68 docs, ~24,502 words), Part A AST extraction (`99` nodes, `233` edges), and Part B parallel semantic extraction across 4 directory-grouped chunks (`68/68` doc coverage verified with 0 unread/partial files), then clustered, labeled all 42 communities, exported `graph.json` + `graph.html`, and ran `diagnose_extraction` health check.
- **Verification:** `diagnose_extraction` reported 527 nodes, 861 edges, 42 communities, and surfaced a health warning (`18` dangling-endpoint edges, `2` directed / `29` undirected collapsed edges; `schema.sql` skipped by AST because `tree_sitter_sql` is not installed). `./scripts/check.sh` passed after final edits.
- **Gotchas / Next:** Remember to run `graphify update .` (per `.agents/rules/graphify.md`) after modifying code files. `graphify-out/.graphify_*` and `graphify-out/cache/` are ignored via `.gitignore` so machine-local paths aren't committed.

## 2026-11-29 20:19 IST (+0530) — Enforce `gravitas` before every task
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Created `.agents/rules/gravitas.md` (`trigger: always_on`), updated `AGENTS.md` (`Before coding`), `docs/development/agent-prompts/00_START_HERE.md` (starter + end-of-task check), and `CHANGELOG.md`; also hardened `scripts/check.sh` secret scan to exclude git-ignored `.env`/`.env.*` and report filenames only.
- **Why:** Ensure every future coding, debugging, review, or repo-changing session grounds before mutating, stays in scope, records policy/decision choices, and proves completion with executable evidence (`VERDICT: PASS/FAIL`), while ensuring local `.env` files never trigger or leak in `scripts/check.sh`.
- **How:** Followed the `.agents/rules/graphify.md` `trigger: always_on` pattern for Antigravity auto-loading and updated `AGENTS.md` and `00_START_HERE.md` so both Antigravity and external agents enforce the same rule.
- **Verification:** Read `.agents/skills/gravitas/SKILL.md`, `.agents/rules/gravitas.md`, `AGENTS.md`, and `00_START_HERE.md`; ran `./scripts/check.sh` (secret scan, ruff, black, 8/8 pytest tests passed) and `git status --short` (confirming `.env` remains untracked/ignored).
- **Gotchas / Next:** Remember `.env` is ignored by `.gitignore` — never read or stage `.env`. Commit these updates in granular commits locally, then confirm with user before pushing `main` (`087e1dd`..HEAD) to `origin`.

## 2026-11-29 20:14 IST (+0530) — T-010: SQLite schema, connection, repositories, and counting tests
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A)
- **What:** Created `src/backend/__init__.py`, `src/backend/db/__init__.py`, `src/backend/db/schema.sql`, `src/backend/db/connection.py`, `src/backend/db/repositories.py`, and `tests/backend/__init__.py`, `tests/backend/test_counts.py`; updated `TASK_TRACKER.md` (`T-010` ☑) and `CHANGELOG.md`.
- **Why:** Establish the SQLite persistence layer, code-only unique-participant SQL counting, pure hypothesis verdict rules, append-only audit log, optimistic locking, and TTL/cascade deletion before building pipeline stages (`T-011`+).
- **How:** Used stdlib `sqlite3` with `isolation_level=None` plus explicit `BEGIN IMMEDIATE` / `SAVEPOINT` in `transaction()`, `PRAGMA foreign_keys=ON`, `journal_mode=WAL`, and `busy_timeout=5000`. All queries are parameterized. Theme participant counting uses `COUNT(DISTINCT participant_id)` over verified claims in active themes (`ready` interviews only), flagging `share < 0.30` (`WEAK_SIGNAL_THRESHOLD`). `compute_hypothesis_verdict` classifies per-participant strongest verified signal so `polite_hypothetical` stays `soft` and mixed support+contradict lands in `mixed`.
- **Verification:** Ran `./scripts/check.sh` and `.venv/bin/pytest -v` — secret scan, `ruff check`, `black --check` (6 files unchanged), and all 8 tests in `tests/backend/test_counts.py` passed in 0.08s. Acceptance check: matches A3 (SQL distinct counting), A4 (weak-signal < 30%), A5 (polite hypothetical never supports), A7/A11 (append-only decisions & cascade delete).
- **Gotchas / Next:** Notice `DATABASE_SCHEMA.md` does not have a `content_hash` column on `interviews`, so T-011 duplicate detection should hash `scrubbed_text` or in-memory uploads without adding undocumented schema columns unless agreed via `DECISIONS.md`. Next recommended tasks: `T-011/T-012` (ingest + scrub + normalize + chunking) and `T-016` (benchmark fixtures), while human teammate completes `T-001` (verify free model IDs in consoles -> `DECISIONS.md` D-007) and `T-003`.

## 2026-11-29 20:06 IST (+0530) — T-002: Repo setup, `.gitignore`, `.env.example`, lint/test scripts
- **Status:** done
- **Who / Tool:** Antigravity coding agent (Owner A setup)
- **What:** Created `.gitignore`, `.env.example`, `pyproject.toml`, `requirements.txt`, and `scripts/check.sh`; pinned approved backend dependencies in `docs/development/DEPENDENCIES.md`; updated `TASK_TRACKER.md` (`T-002` ☑) and `CHANGELOG.md`. Created local `.venv` with Python 3.12.15.
- **Why:** Establish secret hygiene (`.gitignore`, `.env.example`), local CI-less checks (`ruff`, `black`, `pytest`, secret scan), and pinned dependencies before implementing backend modules (`T-010`+).
- **How:** Used variable names/defaults strictly from `ENVIRONMENT.md` in `.env.example` (model IDs left blank until `T-001` console verification), installed only approved packages from `DEPENDENCIES.md`, and configured `scripts/check.sh` to auto-use `.venv/bin/*`.
- **Verification:** Ran `./scripts/check.sh` — secret scan passed, `ruff check` and `black --check` passed (0 Python files yet), `pytest` cleanly skipped (`no test_*.py files yet`), exit code 0.
- **Gotchas / Next:** System Python is 3.14.10; `.venv` uses `uv`-installed Python 3.12.15 (`CODING_STANDARDS.md` targets `py311`, compatible). Next: `T-010` (`src/backend/db/schema.sql`, `connection.py`, `repositories.py`, verdict rules, and pytest tests); human still needs to complete `T-001` (verify free models in consoles -> `DECISIONS.md` D-007) and `T-003`.

## 2026-11-29 19:49 IST (+0530) — Enforce granular commits and push confirmation
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Updated `AGENTS.md`, `docs/development/agent-prompts/00_START_HERE.md`, `docs/development/CONTRIBUTING.md`, `docs/development/IMPLEMENTATION_PLAN.md`, `docs/quality/ACCEPTANCE_CRITERIA.md`, `MEMORY.md`, and `CHANGELOG.md` to forbid bulk `git add .` commits, require separate granular logical commits, commit locally without asking, and ask the user before `git push`.
- **Why:** Keep git history clean and count each logical change individually toward GitHub contributions, while ensuring remote pushes only run with user confirmation.
- **How:** Replaced `"in the same commit"` / `"commit and push"` wording with explicit granular staging rules (never `git add .` or `git add -A`) and a separate user-confirmed `git push` step across `AGENTS.md` and prompt/workflow checklists.
- **Verification:** Reviewed `git diff` across all 7 edited files (no secrets) and committed them in separate logical commits locally without pushing.
- **Gotchas / Next:** Remember to run `git add <files>` and `git commit -m "..."` as separate standalone commands (avoiding `&&` or `-C`) so prefix-based approval works smoothly when committing, and always ask the user before running `git push`.

## 2026-11-29 19:45 IST (+0530) — Add post-task GitHub push rule
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Added the post-task GitHub commit-and-push rule to `AGENTS.md`, `docs/development/agent-prompts/00_START_HERE.md`, `docs/development/CONTRIBUTING.md`, `docs/development/IMPLEMENTATION_PLAN.md`, `docs/quality/ACCEPTANCE_CRITERIA.md`, `MEMORY.md`, and `CHANGELOG.md`.
- **Why:** Ensure every completed task is not only documented in `MEMORY.md`, `CHANGELOG.md`, and `TASK_TRACKER.md`, but also committed and pushed to GitHub (`origin`) so teammates and remote history stay up to date.
- **How:** Updated `Engineering rules` and `Definition of done (per task)` in `AGENTS.md`, both prompt templates in `00_START_HERE.md`, and matching checklists in `CONTRIBUTING.md`, `IMPLEMENTATION_PLAN.md`, and `ACCEPTANCE_CRITERIA.md`, guarding pushes with verification and no-secrets checks.
- **Verification:** Reviewed `git diff` across all modified markdown files (no secrets, no code/schema drift); committing and pushing to `origin`.
- **Gotchas / Next:** Remember `CONTRIBUTING.md` branch workflow (`feat/T-0xx-name`) for feature tasks—push to the task's remote branch on `origin` (or `main` when working directly on docs/setup) and never commit `.env` or secrets.

## 2026-11-29 19:41 IST (+0530) — Consolidate `.agent/skills` into `.agents/skills`
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Moved all 27 skill folders from `.agent/skills/` into `.agents/skills/` and removed the empty `.agent/skills/` and `.agent/` directories.
- **Why:** Consolidate workspace skills under the single `.agents/skills/` directory already used by `.agents/rules/`, `.agents/workflows/`, and the other installed skills (`context7-cli`, `context7-mcp`, `find-docs`, `gravitas`).
- **How:** Checked for name collisions (none across the 27 moved and 4 existing skill folders), moved with `mv -n .agent/skills/* .agents/skills/`, and removed empty directories with `rmdir`.
- **Verification:** `rmdir` exited 0 (confirming `.agent/` is completely removed and had no hidden files); `ls -la /home/laik/VeriSynth/.agents/skills` confirmed 31 skill folders present; `git status --short` verified clean state.
- **Gotchas / Next:** Notice `skills-lock.json` only tracks the 4 skills originally installed via CLI (`context7-cli`, `context7-mcp`, `find-docs`, `gravitas`); the 27 moved skills are local folders under `.agents/skills/` and remain untracked by `skills-lock.json`.

## 2026-11-29 19:30 IST (+0530) — Setup task-by-task coding memory (`MEMORY.md`)
- **Status:** done
- **Who / Tool:** Antigravity coding agent (per user request)
- **What:** Created `MEMORY.md` at repo root and wired the post-task memory rule into `AGENTS.md`, `docs/development/agent-prompts/00_START_HERE.md`, `docs/development/CONTRIBUTING.md`, `docs/architecture/PROJECT_STRUCTURE.md`, `docs/development/IMPLEMENTATION_PLAN.md`, `docs/quality/ACCEPTANCE_CRITERIA.md`, `README.md`, and `CHANGELOG.md`.
- **Why:** `docs/memory/` only specifies VeriSynth's runtime SQLite run-memory (`D-008`) and does not track coding-session progress. Adding root `MEMORY.md` gives human teammates and future AI coding agents a persistent log of what changed, why, how, and when across tasks.
- **How:** Placed `MEMORY.md` at repo root matching existing uppercase root docs (`README.md`, `AGENTS.md`, `CHANGELOG.md`, `TASK_TRACKER.md`), using newest-first ordering like `CHANGELOG.md`, and updated `AGENTS.md` (Engineering rules + Definition of done) and `00_START_HERE.md` prompts so every future task records an entry before finishing.
- **Verification:** Read all updated files and ran `git status` / `grep` checks to confirm references and doc count consistency (`README.md` index updated from 47 to 48 files). No application code or tests exist yet (`src/` and `tests/` empty).
- **Gotchas / Next:** Do not confuse root `MEMORY.md` (engineering task log) with `docs/memory/` (runtime SQLite run-memory spec). Next task in `TASK_TRACKER.md` is `T-001` (human verifies free models/limits in provider consoles, then agent updates `DECISIONS.md` D-007 and `.env.example`/`ENVIRONMENT.md`).
