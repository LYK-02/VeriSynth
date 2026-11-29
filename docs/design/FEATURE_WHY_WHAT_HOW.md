# FEATURE WHY / WHAT / HOW

Related: `FEATURE_SPECIFICATIONS.md`, `EDGE_CASES.md`, `ACCEPTANCE_CRITERIA.md`.
Format per feature: WHY · WHAT · HOW (front/back/db/API/state) · USER FLOW · EDGE CASES · ACCEPTANCE.

## F1 Run setup with hypotheses
**WHY** Beliefs written *before* analysis let the agent test them instead of confirming whatever it finds (anti-confirmation-bias; supports the Human Judgment criterion).
**WHAT** Inputs: 1–3 hypotheses, consent, optional names to scrub. Output: run + one-time token. Limits: ≤ 240 chars each.
**HOW** Frontend form (S2) → `POST /runs`; backend inserts `runs`, `hypotheses`, hashes token; returns token once; frontend stores id/token in sessionStorage. State: form state local (`STATE_MANAGEMENT.md`).
**FLOW** User types beliefs → ticks consent → adds interviews → Start.
**EDGE** Empty/overlong hypothesis → inline error; consent unticked → button disabled; duplicate submit → idempotent by disabling button + server rejects second `start`.
**ACCEPT** Cannot start without ≥ 1 hypothesis and consent; token never retrievable again.

## F2 Interview ingestion
**WHY** Founders have messy inputs (notes, transcripts, audio).
**WHAT** Accepts txt/vtt/md/paste (audio optional). Assigns participant ids P01…. Rejects binary junk.
**HOW** Multipart upload → type/size validation → decode UTF-8 (fallback latin-1 with warning) → parse speakers (`Interviewer:`/`Q:`/VTT cues) → hold raw text in memory → F3.
**FLOW** Drop files → rows appear with word counts → fix labels → remove mistakes.
**EDGE** Same file twice → warn duplicate by content hash; < 150 words → `too_short` (excluded from denominator, listed); empty file → error row; > 25 interviews → blocked.
**ACCEPT** 12 benchmark files ingest in < 5 s; invalid files produce a specific reason.

## F3 Local PII scrub
**WHY** Free-tier providers may use inputs; minimize personal data leaving the server.
**WHAT** Replaces emails, phones, URLs, long digit strings, and user-listed names with `[EMAIL]`, `[PHONE]`, `[URL]`, `[ID]`, `[NAME]`.
**HOW** `pipeline/scrub.py` regex + case-insensitive whole-word replacement; runs before any network call; raw text discarded after.
**EDGE** Unlisted names remain (disclosed limit in `KNOWN_ISSUES.md`); scrub must not alter participant labels.
**ACCEPT** Unit tests: emails/phones/URLs removed; listed names removed; text length otherwise preserved.

## F4 Transcription (optional audio)
**WHY** Founders record calls. **WHAT** Audio → text via Groq Whisper, then F3. **HOW** Backend streams file to Groq; enforces minutes cap; deletes audio after success. **EDGE** Rate limit → wait/retry; unsupported codec → error row; over cap → block with message. **ACCEPT** One 5-minute sample transcribes and flows through the pipeline.

## F5 Claim extraction
**WHY** Themes need atomic, quotable evidence. **WHAT** Per chunk, LLM returns JSON claims: `participant_id, claim_type, summary, quote, hypothesis_ref, stance`. **HOW** Chunk by turns (≤ 2,500 tokens, never split a turn if avoidable); prompt demands verbatim quotes and forbids counts; Pydantic validation; usage logged. **EDGE** Invalid JSON → repair retry; empty result chunk → fine. **ACCEPT** ≥ 90% of benchmark seeded claims extracted (target; measured, not assumed).

## F6 Deterministic verification
**WHY** The #1 failure of chat summaries is invented or altered quotes and miscounted speakers. **WHAT** Marks each claim verified only if its normalized quote is an exact substring of that participant's interviewee text. **HOW** Normalize (Unicode NFKC, lowercase, collapse whitespace, straighten quotes/dashes) both sides; find offsets via position map back to scrubbed text; check speaker; length 5–60 words. **EDGE** Quote spans two turns → fail `not_found`; quote from interviewer → `wrong_speaker`. **ACCEPT** Planted fake quote in test is rejected 100% of the time; 0 unverified quotes reach UI themes or brief.

## F7 Theme clustering
**WHY** Raw claims are too many to judge. **WHAT** LLM groups verified claim ids into 3–12 themes with titles/descriptions. **HOW** Input: claim id, type, summary, participant id (no counts); output: theme → claim ids; code rejects unknown ids, assigns orphan claims to "Unthemed", recomputes counts in SQL. **EDGE** One participant dominates a theme → count shows unique participants, not claims; hallucinated claim id dropped and logged. **ACCEPT** Every verified claim in exactly one active theme.

## F8 Founder Review Gate (core)
**WHY** Judgment must stay with the founder; this is the hackathon's central requirement. **WHAT** Approve / Merge / Split / Rename / Reject with notes; Lock needs zero undecided. **HOW** UI S4 → decision endpoints with `expected_version` and idempotency keys → append `decisions` row in the same transaction as the change → UI updates optimistically and reconciles. **FLOW** Select theme → read quotes → act → toast + Undo. **EDGE** Two tabs editing → `VERSION_CONFLICT` refresh; Undo after lock → disabled; merging a rejected theme → blocked. **ACCEPT** Brief endpoint returns `NOT_LOCKED` until lock; every action visible in audit log with before/after.

## F9 Hypothesis audit
**WHY** Founders need "is my belief supported?" not just themes. **WHAT** Per hypothesis: support/contradict/soft counts of unique participants and a verdict from fixed rules. **HOW** Code uses claim `stance` + `claim_type` (see `VALIDATION_RULES.md`); LLM never outputs a verdict. **EDGE** Participant with both support and contradiction → "mixed" bucket. **ACCEPT** Verdicts for the benchmark match `expected_counts.json`.

## F10 Decision brief and export
**WHY** Deliverable the founder can act on and share. **WHAT** Markdown + JSON of verdicts, approved themes, quotes, rejected appendix, method note. **HOW** LLM writes narrative from approved data; code then checks every quoted string and every number against the DB; mismatch → section regenerated or replaced by template text. **EDGE** Brief provider fails → deterministic template brief (no narrative) still available. **ACCEPT** 0 unverified strings; downloads open correctly.

## F11 Audit log
**WHY** Proves human oversight (Human Judgment and Responsible AI sections). **WHAT** Append-only list of decisions. **HOW** `decisions` table; S6 + export. **ACCEPT** Each decision from a test script appears exactly once.

## F12 Benchmark pack
**WHY** Judges need a free, instant test and we need a reproducible time-saved trial. **WHAT** 12 synthetic interviews with seeded themes, 3 polite false signals, 2 contradictions, 1 similar-name speaker trap, 1 too-short interview, plus ground truth. **HOW** Fixtures in `tests/fixtures/`; `POST /demo/benchmark` copies them into a run. **ACCEPT** One click reaches Review Gate in ≤ 4 min.

## F13 Provider failover
**WHY** Free tiers rate-limit; demo must survive. **WHAT** Automatic provider switching with UI notice. **HOW** `INTEGRATION_SPEC.md` router. **ACCEPT** Test with mocked 429 on primary completes on fallback with notice logged.
