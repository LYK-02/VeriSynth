# PRD — VeriSynth

Related: `SCOPE.md`, `USER_PERSONAS.md`, `FEATURE_SPECIFICATIONS.md`, `ACCEPTANCE_CRITERIA.md`.

## 1. Summary
VeriSynth is a free-model AI workflow that turns raw customer-discovery interviews into a **quote-verified evidence matrix** and a **hypothesis audit**, with a mandatory **human review gate** before any conclusion is produced.

## 2. Problem
Early-stage founders run 10–20 discovery interviews, then lose hours re-reading transcripts, hand-coding themes and counting "how many people said this." General chatbots are fast but mix up speakers, paraphrase quotes and invent counts. Dedicated tools (Dovetail, Condens, Looppanel) are priced for teams. *Evidence note:* hour-loss figures for this task are estimates from the market research report, not proven statistics.

## 3. Goals (map to judging criteria)
| Goal | Criterion (weight) | Measure |
|---|---|---|
| Cut synthesis time on 12 interviews | Business value & time saved (25%) | Stopwatch: manual vs VeriSynth incl. review time |
| Founder must judge, not rubber-stamp | Human judgment (20%) | Review gate cannot be skipped; audit log of every decision |
| Reliable, reproducible workflow | Agent design (20%) | 0 unverified quotes in output; failover works; benchmark tests pass |
| Free-model only | Frugality (15%) | No paid keys at runtime; disclosure table |
| Usable without help | UX (10%) | Cold user completes benchmark run unaided |
| Honest docs | Docs/Responsible AI (10%) | Disclosure, limits, bias, failure cases written |

## 4. Non-goals
Live meeting bots, CRM writes, user accounts/teams, multi-language support, long-term cross-project memory, sentiment scoring, any paid API.

## 5. Users
Primary: pre-seed founder doing discovery. See `USER_PERSONAS.md`.

## 6. Core capabilities (see `FEATURE_SPECIFICATIONS.md`)
F1 Run setup with hypotheses · F2 Interview ingestion (txt/vtt/md/pasted/audio) · F3 Local PII scrub · F4 Transcription · F5 Claim extraction · F6 Deterministic verification · F7 Theme clustering · F8 Founder Review Gate · F9 Hypothesis audit · F10 Decision brief export · F11 Audit log · F12 Benchmark demo pack · F13 Provider failover.

## 7. Key product rules
1. The LLM never produces a count or a quote that is not verified by code.
2. Final brief generation is locked until every theme is Approved/Merged/Split/Rejected.
3. Every human decision is logged with before/after.
4. Polite hypotheticals ("sounds nice") never count as support for a hypothesis.
5. Themes supported by < 30% of all interviewees show a Weak-signal badge.

## 8. Success metrics
Benchmark: 12 synthetic interviews → 100% of output quotes verified; unique-participant counts equal ground truth (`tests/fixtures/expected_counts.json`) for all seeded themes; time reduction vs manual **to be measured, not assumed** (target ≥ 70%).

## 9. Deadlines
Submit by Dec 17 2026 (buffer day). Official: Dec 18 2026, 5:00 PM Paris (9:30 PM IST). Plan: `IMPLEMENTATION_PLAN.md`.
