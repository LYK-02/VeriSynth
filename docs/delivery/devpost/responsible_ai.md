# Responsible AI, Privacy, Limits & Observed Failure Cases

Related: [`docs/memory/MEMORY_PRIVACY.md`](../../memory/MEMORY_PRIVACY.md), [`docs/quality/KNOWN_ISSUES.md`](../../quality/KNOWN_ISSUES.md), [`docs/quality/SECURITY.md`](../../quality/SECURITY.md), [`docs/quality/EDGE_CASES.md`](../../quality/EDGE_CASES.md), [`docs/quality/BUG_TRACKING.md`](../../quality/BUG_TRACKING.md).

---

## 1. Data Categories & Synthetic Demo Policy
- **Public benchmark (`P01`–`P12`):** 100% synthetic B2B invoice-reconciliation discovery interviews created specifically for this repository (`tests/fixtures/benchmark/`). No real customer data or third-party personal interviews are included in the repository or public demo pack (`D-012`).
- **User-uploaded runs (`/new`):** Users must confirm via a required consent checkbox (`CONSENT_REQUIRED`) that uploaded transcripts contain no unauthorized third-party personal data and that **locally scrubbed** text may be transmitted to free-tier external providers (`Google AI Studio Gemini`, `Groq`, `NVIDIA NIM`, `OpenRouter`), which may retain or use free-tier inputs under their respective terms (for example, Gemini free-tier inputs may be used to improve Google products).

---

## 2. Privacy & Security Controls (Verified in Code)

| Boundary / Threat | Implemented Control | Module |
|---|---|---|
| Local pre-network PII scrub | Replaces URLs (`[URL]`), emails (`[EMAIL]`), phone numbers (`[PHONE]`), 6+ digit / SSN IDs (`[ID]`), and user-listed names (`[NAME]`) locally before any LLM network call while protecting speaker prefixes (`Interviewer:`, `Participant:`, `P01:`) | `src/backend/pipeline/scrub.py` |
| No raw content retention | Raw uploaded text is scrubbed in memory (`interviews`, `turns`); optional audio uploads (`.mp3`/`.wav`/`.m4a`, `<= 25 MB`, `MAX_AUDIO_MINUTES_PER_RUN=60`) are staged ephemerally outside SQLite by UUID and deleted immediately after Groq Whisper transcription + local scrub, on delete, or on 24 h TTL purge | `src/backend/api/interviews.py`, `pipeline/transcribe.py`, `pipeline/runner.py` |
| Run isolation & ephemeral TTL | Each run receives a 128-bit random capability token (`secrets.token_urlsafe(16)`), stored only as a SHA-256 hash (`token_hash`) and checked in constant time (`hmac.compare_digest`; `404 RUN_NOT_FOUND` on wrong token). Browser stores tokens in `sessionStorage` only (no cookies, no `localStorage`, no analytics). Auto-purge runs at startup and every 30 min after `RUN_TTL_HOURS=24`, plus immediate cascade `DELETE /api/runs/{id}` | `src/backend/security/tokens.py`, `src/backend/main.py`, `src/frontend/lib/api.ts` |
| Zero content logging | Structured JSON logs (`verisynth.*`) emit only hashed run IDs, stage, provider, model, latency, `ok`, and error codes — never transcripts, prompts, completions, or tokens | `src/backend/util/logging.py`, `src/backend/llm/router.py` |
| Prompt-injection resistance | Untrusted transcripts sit inside `<<<BEGIN_TRANSCRIPT_DATA>>>` / `<<<END_TRANSCRIPT_DATA>>>` delimiters; responses pass strict Pydantic validation; unknown `participant_id` or `claim_id` values are dropped; quotes/counts/verdicts never come from the LLM | `src/backend/llm/prompts/*.md`, `llm/schemas.py`, `pipeline/verify.py`, `pipeline/cluster.py` |
| XSS & upload safety | React text escaping with offset-based `<mark>` highlighting (zero `dangerouslySetInnerHTML`), CSP + `X-Frame-Options: DENY` + `X-Content-Type-Options: nosniff` + `Referrer-Policy: no-referrer`, extension + UTF-8 binary sniff, `<= 1 MB` per interview, `5–25` interview cap | `src/frontend/next.config.ts`, `QuoteBlock.tsx`, `src/backend/security/validation.py` |

---

## 3. Known Limitations, Bias & Honest Mitigations (`KNOWN_ISSUES.md` `K1`–`K12`)

| ID | Limitation / Bias Risk | Impact | Implemented / Documented Mitigation |
|---|---|---|---|
| **K1** | Regex + user-supplied name scrub is heuristic | Unlisted names, company nicknames, or indirect context clues can still reach external free-tier providers | Required consent checkbox; synthetic public benchmark; warn users never to upload sensitive third-party PII |
| **K2** | Deterministic exact normalized substring verification (`5–60` words) | Lower recall if the LLM edits or paraphrases a valid quote | Prompts demand verbatim copy; failed quotes are surfaced transparently in the Review Gate **Unverified tray** with reason (`not_found`, `wrong_speaker`, `too_short`, `too_long`) rather than silently invented |
| **K3** | LLM theme clustering can over-split, over-merge, or bias labels by wording | Misleading initial theme names or groupings | Mandatory human Review Gate (`Approve`, `Merge`, `Split`, `Rename`, `Reject`) with verbatim quotes visible per participant |
| **K4** | Claim `claim_type` and `stance` labels are LLM suggestions | Margin-of-error classification on subtle objections vs `paid_signal` vs `polite_hypothetical` | Explicit deterministic verdict rules (`VALIDATION_RULES.md`), `How computed` modal, and founder reject/split/rename audit log |
| **K5** | English-only support | Non-English transcripts fail prompt/verification assumptions | Explicitly scoped out in `SCOPE.md` and disclosed |
| **K6** | Small sample sizes (`5–25`, benchmark `N = 11` ready) | Percentage shares are descriptive, not statistically significant | Themes `< 30%` carry a `Weak signal` badge; brief `"How this was verified"` note explicitly states sample shares are non-statistical |
| **K7** | Free-tier rate limits, daily caps, and model deprecations | Throttling or stage failures under heavy load | Env-driven model IDs, 5-provider failover, Groq TPM bucket (`6000`), NVIDIA RPM limiter (`30`), max 3 concurrent runs, resumable `POST /retry` |
| **K8** | Free-host cold starts and ephemeral local SQLite disk | First request after sleep takes > 5 s; container restarts lose local DB | Cold-start banner shown after `5 s` on S1/S2/S3; `mark_interrupted_runs` makes in-flight runs retryable; 24 h TTL assumes ephemeral runs |
| **K9** | No speaker diarization for audio | Mixed interviewer/interviewee turns in raw audio transcripts | Text with speaker labels preferred; optional audio path (`T-031`) discloses lack of diarization in S2 and falls back to `unknown`-speaker verification |
| **K10** | Synthetic benchmark ≠ messy real interviews | Benchmark accuracy can overstate real-world messy-transcript recall | Disclosed upfront (`Specimen` & brief notes); test with scrubbed consented real notes when available |
| **K11** | No user accounts or login | Anyone holding a run link + capability token can view/edit during the 24 h window | 128-bit hashed tokens, `sessionStorage` only, `?t=` URL query strip, `24 h` TTL purge, immediate `Delete this run` |
| **K12** | Verbosity / repetition bias | One verbose participant repeating a pain 3+ times could skew perceived importance | SQL counts **`COUNT(DISTINCT participant_id)`** per theme (`P01` repeating 3x counts as `1`), never raw claim count |

---

## 4. Real Failure Cases Observed During Testing & Hardening

*(Formal production issue table [`BUG_TRACKING.md`](../../quality/BUG_TRACKING.md) currently lists `(none yet)` ahead of public deployment. The following concrete engineering/model failure modes were observed and fixed during local verification and recorded in [`MEMORY.md`](../../../MEMORY.md):)*

1. **Hybrid-thinking free model timeout & retired model ID (`D-015`, `2026-12-01`):**
   - *Failure observed:* `nvidia/nemotron-3.5-super-vl-120b-a12b` emitted ~`6,766` hidden reasoning tokens (`~43 s` per interview chunk), tripping the initial `30 s` provider timeout (`PROVIDER_UNAVAILABLE`), while candidate `nvidia/llama-3.1-nemotron-70b-instruct` returned HTTP `410` (retired). Sequential extraction across 11 interviews also threatened the 4-minute acceptance budget (`A1`).
   - *Fix & guardrails added:* Raised `DEFAULT_TIMEOUT_SECONDS` to `90 s`, disabled hidden reasoning (`chat_template_kwargs: {"enable_thinking": false}`) for `nvidia/nemotron-3*`, verified `nvidia/nemotron-3.5-lightning-30b-a3b` via `/v1/models`, added bounded 4-worker parallel extraction behind `ProviderRouter.db_lock`, and hardened `schemas.py` against `<think>` prefixes and `"null"` strings (`25.53 s` local `extract + cluster` runtime, `12/12` calls OK, `0` retries).
2. **WCAG AA contrast failure on semantic green badge (`2026-11-30`):**
   - *Failure observed:* `@axe-core/playwright` flagged `#2E7D5B` text on `#EAF2EF` badge tint at `4.39:1` contrast (below WCAG 2.1 AA `4.5:1`).
   - *Fix:* Switched tinted badge text to `--ink` (`#1C1B19`) paired with semantic colored icons (`> 14:1` contrast) and verified `0` Axe violations across `S1`–`S6`.
3. **Fake-clock hydration race on S3 processing test (`2026-12-01`):**
   - *Failure observed:* Under Playwright `page.clock.install()`, `fastForward(5100)` fired during client route transition before S3 mounted `useColdStartNotice`, causing the 5 s cold-start notice test to miss its timer.
   - *Fix:* Synchronized the E2E test on the outgoing `/api/runs/{id}` request and rendered heading before advancing the fake clock.
4. **Deployed `extract` `PROVIDER_UNAVAILABLE`, cooldown cascade & Whisper-only gating (`2026-12-17`):**
   - *Failure observed:* On public deployment, runs paused at `extract (PROVIDER_UNAVAILABLE)` while S3 displayed `Active provider: Waiting for provider assignment` because `/api/health` checked keys without paired `MODEL_*` vars, missing `Retry-After` `429`s imposed 60s lockouts across 4 parallel workers, `Retry stage` neither cleared cooldowns nor held SWR polling past SQLite transition, and `limit=20` event slicing hid earlier provider failures. Separate audit also caught Whisper-only Groq audio config returning `groq: false` and hardcoded E2E paths (`B-001`–`B-004` in `BUG_TRACKING.md`).
   - *Fix:* Matched `provider_health_flags()` and startup checks to runnable `(credential + MODEL_*)` requirements, stripped outer env quotes, defaulted missing `429` `Retry-After` to `8s` with serialized `<=15s` burst recovery, added safe HTTP status hints and `get_latest_run_provider()`, cleared cooldowns + stabilized polling on `retry`, enabled Whisper-only `GroqProvider` fallback inside `transcribe()`, and added 7 backend regression tests (`78/78` pytest, `14/14` Playwright E2E + Axe).
5. **Not yet tested / open verification gaps:** Live public-host cold starts and full `A1`–`A16` incognito benchmark run against the redeployed backend (`T-026`), Gemini/Groq/OpenRouter live console quotas and failover under real multi-provider 429s (`T-001`), and `T-030` 2-reviewer stopwatch trials remain **not yet measured**.
