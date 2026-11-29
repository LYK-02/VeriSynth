# SCOPE

Related: `PRD.md`, `IMPLEMENTATION_PLAN.md`, `DECISIONS.md`.

## MVP (ship by Dec 15; polish Dec 16–17)
- New run: 1–3 hypotheses, upload/paste 5–25 interviews, consent notice.
- Pipeline through verification and clustering with progress display.
- Founder Review Gate: Approve / Merge / Split / Rename / Reject; weak-signal badges; quote highlights.
- Hypothesis audit with computed verdicts.
- Final brief (Markdown + JSON) + audit log view.
- Benchmark pack loader (12 synthetic interviews) + one-click demo.
- Provider failover + token counters.
- Delivery assets: architecture diagram, AI Disclosure, Time-Saved Report, Human Judgment, Responsible AI.

## Should-have (only if MVP is green by Dec 13)
- Audio upload via Groq Whisper (text path must work first; D-006).
- Follow-up interview questions from weak/contradicted hypotheses.
- Audit log CSV export.

## Won't-have
Accounts, teams, billing, Zoom/Meet bots, CRM sync, non-English, sentiment charts, vector search, mobile app.

## Boundaries
- Max 25 interviews/run; max 60 audio minutes/run (assumption; verify Groq limits).
- Landing page is last priority; a working agent outranks marketing pages.
- No feature may add a paid dependency.

## Cut order if late (first cut → last)
Follow-up questions → CSV export → landing polish → audio → Split action → (never cut) verification, review gate, audit log, benchmark pack, disclosure docs.
