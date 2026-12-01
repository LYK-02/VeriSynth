# Human Judgment & Enforced Review Gate

Related: [`docs/delivery/DEMO_GUIDE.md`](../DEMO_GUIDE.md), [`docs/design/FEATURE_WHY_WHAT_HOW.md`](../../design/FEATURE_WHY_WHAT_HOW.md), [`docs/architecture/DATABASE_SCHEMA.md`](../../architecture/DATABASE_SCHEMA.md), [`docs/quality/ACCEPTANCE_CRITERIA.md`](../../quality/ACCEPTANCE_CRITERIA.md).

## Why Human Judgment Matters Here
Customer discovery synthesis is high-leverage product decision work, not clerical summarization. Whether five customers share an urgent workflow pain or three customers merely gave polite hypothetical encouragement (*"sounds cool, maybe later"*) determines whether a founder spends months building the right feature or the wrong one.

VeriSynth splits responsibilities cleanly: **AI accelerates reading and grouping; code enforces grounding and math; the founder retains final editorial and strategic judgment.**

---

## 1. Separation of Responsibilities

| Responsibility | Owner | Enforced In Code By |
|---|---|---|
| Propose candidate claims & theme clusters | Free-tier LLM | `src/backend/pipeline/extract.py`, `cluster.py`, `llm/schemas.py` |
| Verify verbatim quotes & speaker attribution (`5–60` words, interviewee turns only) | **Deterministic code** | `src/backend/pipeline/verify.py` (`normalize_with_map`) |
| Count unique participants & flag weak signals (`< 30%`) | **SQL / code** | `src/backend/db/repositories.py` (`COUNT(DISTINCT participant_id)`) |
| Classify hypothesis verdicts (quarantining `polite_hypothetical` as `soft`) | **Deterministic rules** | `repositories.compute_hypothesis_verdict` |
| Judge which themes are real, merged, split, renamed, or rejected noise | **Human founder** | `S4 Review Gate` (`/runs/[id]/review`) + `/api/runs/{id}/themes/*` |
| Unlock and export decision brief | **Human founder + server gate** | `POST /api/runs/{id}/lock` (`UNDECIDED_THEMES`), `GET /brief` (`NOT_LOCKED`) |
| Verify brief prose contains zero invented quotes or counts | **Deterministic code** | `src/backend/pipeline/brief.py` (`verify_brief_section` + template fallback) |

---

## 2. How the Review Gate Is Enforced (Not Advisory)

1. **Brief generation is server-locked (`A6`):**
   - Pipeline execution stops at `runs.state = 'awaiting_review'`.
   - Calling `GET /api/runs/{id}/brief` before human lock returns HTTP `409` (`NOT_LOCKED`), and the UI redirects back to the Review Gate (`S4`).
   - Calling `POST /api/runs/{id}/lock` while *any* active theme still has `status = 'proposed'` fails on the server with HTTP `409` (`UNDECIDED_THEMES`). Every active theme must be explicitly `approved` or `rejected` (including after any `merge` or `split` produces new active proposals).
2. **Founder controls over AI grouping (`F8`):**
   - **Approve / Reject:** Accept a theme into the final brief or exclude it (with an optional one-line rejection reason surfaced in the brief's *Rejected by founder* appendix).
   - **Merge:** Combine duplicate AI themes into one founder-titled theme, automatically re-computing unique participant counts in SQL across the union of verified claims.
   - **Split:** Drag/assign claims across 2+ new founder-defined sub-themes when an LLM over-grouped distinct pains, again recalculating SQL counts per split group.
   - **Rename:** Replace vague AI theme titles with founder language (`3–80` characters).
   - **Inspect Unverified Tray:** Review paraphrased or rejected quotes (excluded from counts) alongside exact `±300`-char transcript context around verified quotes so the founder can catch over-eager extraction or missing nuance.
3. **Safety against rubber-stamping & concurrency bugs:**
   - **Optimistic locking (`VERSION_CONFLICT`):** Every theme mutation carries `expected_version`, preventing stale browser tabs from silently overwriting a decision.
   - **Idempotency (`Idempotency-Key`):** Prevents double-clicks or flaky retries from recording duplicate audit entries.
   - **8-second compensating Undo:** Reverses accidental single-theme Approve/Reject/Rename decisions prior to lock while preserving an explicit compensating audit trail; Undo is disabled permanently once locked.
4. **Append-only `decisions` Audit Log (`F11`):**
   - Every `approve`, `reject`, `merge`, `split`, `rename`, `lock`, `retry_stage`, and compensating `undo` inserts an immutable row (`theme_id`, `action`, `before_json`, `after_json`, `note`, `created_at`) inside the same SQLite transaction as the state change.
   - Founders and judges inspect the full decision history in `S6 Audit Log` (`/runs/[id]/audit`), filter by action, and export it as formula-safe CSV.
