# UI/UX SPECIFICATION

Related: `DESIGN_SYSTEM.md`, `APP_FLOW.md`, `FEATURE_SPECIFICATIONS.md`, `STATE_MANAGEMENT.md`.
Breakpoints: mobile < 640, tablet 640–1023, desktop ≥ 1024. Every screen: loading = skeleton blocks (no spinner-only); error = Banner with retry; empty = explanatory text + action.

## S1 Landing `/`
- **Purpose/user:** explain and let judge/founder start in one click. P1, P3.
- **Layout:** header (wordmark, "Free models only" badge, repo link) · hero (serif headline "Interview synthesis you can verify", subhead, 2 buttons: *Try the 12-interview benchmark*, *Use my interviews*) · review-screen screenshot · How it works (5 steps) · Time saved (measured numbers, filled after trial) · Responsible AI summary · footer.
- **States:** loading n/a; error if benchmark creation fails → Banner + retry; success → navigate.
- **Responsive:** hero stacks on mobile; screenshot below text. **A11y:** headings in order; buttons labeled. **Motion:** fade-in only.

## S2 New Run `/new`
- **Purpose:** collect hypotheses, interviews, consent. **Layout:** single column, 3 numbered cards.
  1. *Hypotheses* — 1–3 text inputs (≤ 240 chars, counter), helper text with example.
  2. *Interviews* — drop zone (txt, vtt, md, mp3/wav/m4a if audio enabled) + "Paste notes" tab; list of added interviews with participant label (editable, default P01…), word count, remove button; min 5 shown as progress "3 of 5 minimum".
  3. *Privacy* — optional "names to remove" tag input; consent checkbox (required) with plain-language text; link to Responsible AI.
- **Buttons:** *Start analysis* (disabled until valid; tooltip lists what's missing).
- **Validation:** inline per `VALIDATION_RULES.md`. **States:** uploading (per-file progress), file error row (red text + reason), empty list text "No interviews yet."
- **Responsive:** drop zone full width; list becomes cards on mobile.

## S3 Processing `/runs/{id}/processing`
- **Purpose:** show progress honestly. **Layout:** Stepper (Ingest, Scrub, Transcribe*, Extract, Verify, Cluster, Review) + current activity line ("Extracting claims: interview 7 of 12") + provider note ("Using Gemini" / "Switched to backup model") + event log (collapsed).
- **States:** running; failed_retryable → Banner with *Retry stage*; failed_final → Banner + *Start over*; auto-redirect to S4 at `awaiting_review`.
- **Polling:** every 2 s (4 s after 60 s). **A11y:** `aria-live` for stage changes.

## S4 Review Gate `/runs/{id}/review` (core screen)
- **Purpose:** founder judges AI output. **Layout (desktop):** top bar (run summary: "12 interviewees · 9 themes · 6 undecided", **Lock & generate brief** button disabled until 0 undecided) · left column (40%) Hypothesis audit cards then Theme list · right column (60%) Evidence panel for selected theme (QuoteBlocks grouped by participant, context expand, unverified tray tab).
- **ThemeRow:** title, CountBar "4 / 12", badge (Weak signal if < 30%), claim-type chips, actions Approve / Merge / Split / Rename / Reject.
- **Hypothesis card:** text, verdict badge (Supported / Contradicted / Insufficient / Mixed), numbers "support 2 · contradict 6 · soft 3 of 12", method link "How computed".
- **Interactions:** Approve/Reject immediate with Undo toast (8 s) → calls API with `expected_version`; Merge opens modal (pick 2+ themes, new title); Split opens drawer (drag claims into 2+ groups, title each); Reject asks optional one-line reason (inline, not modal). Keyboard shortcuts: ↑/↓ select, A approve, R reject (documented in a "?" popover).
- **States:** loading skeleton rows; empty (no themes: "No verifiable themes found — add more interviews or detail" + Start over); error banner; conflict (VERSION_CONFLICT) → toast "Updated elsewhere — refreshed".
- **Tablet:** evidence panel opens as a right drawer. **Mobile:** list → tap opens full-screen evidence view with sticky action bar.
- **A11y:** list is a `listbox`; badges text+icon; decisions announced via aria-live.

## S5 Final Brief `/runs/{id}/brief`
- **Layout:** title, run facts (interviews, date, models used), sections: Hypothesis verdicts · Approved themes with counts and quotes (footnote-style participant tags) · Contradictions & weak signals · What founder rejected (appendix) · Suggested next interview questions (if enabled) · "How this was verified" note. Buttons: Download .md, Download .json, View audit log, Delete run.
- **States:** generating (skeleton + stepper step "Brief"); error → retry.
- **Print:** clean serif print stylesheet.

## S6 Audit Log `/runs/{id}/audit`
Table: time, action, theme, before → after summary, note. Filters by action. Export CSV (should-have). Empty: "No decisions yet."

## S7 Expired/Not found `/expired`
Text: "This run no longer exists. Runs are deleted after 24 hours." + *Start a new run*.

## Global
Toasts bottom-center; modals trap focus; Responsible AI modal reachable from footer and S2 consent text.
