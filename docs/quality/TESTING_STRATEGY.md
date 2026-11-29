# TESTING STRATEGY

Related: `EDGE_CASES.md`, `ACCEPTANCE_CRITERIA.md`, `../design/VALIDATION_RULES.md`.

## Test pyramid
| Level | Tools | Must cover |
|---|---|---|
| Unit (backend) | pytest | normalize/verify (exact, planted fake, wrong speaker, length), counting (distinct participants), hypothesis verdict rules, scrub, chunking, router failover (respx mocks 429/5xx/invalid JSON) |
| API | pytest + test client | every endpoint happy/error path; `NOT_LOCKED`, `UNDECIDED_THEMES`, `VERSION_CONFLICT`, idempotency, token checks, rate limit |
| Pipeline integration | pytest with **mock LLM** returning fixture JSON | full run reaches `awaiting_review`; stage retry; interrupted resume |
| Live-provider smoke | manual script | 1 benchmark run per free provider on Dec 1, Dec 12, Dec 16 |
| E2E | Playwright | benchmark flow: start → review → reject/merge/approve → lock → download |
| Accessibility | axe + manual keyboard | S2, S4, S5 |
| Responsive | manual 375/768/1280 | S2, S4 |

## Ground truth
`tests/fixtures/expected_counts.json` lists, for the 12 synthetic interviews, the planted themes with the exact participants who voiced them, the polite false signals, contradictions, the similar-name trap, and the too-short interview. Test: pipeline counts (with a deterministic mock extractor) equal ground truth; live-model runs report precision/recall of seeded claims (measured and disclosed, not asserted).

## Time-saved trial (for the Time-Saved Report)
- Same 12 interviews, 2 people. **Manual:** read all, log objections in a spreadsheet, count unique participants, copy quotes; stopwatch start→finished brief. **VeriSynth:** upload→Review Gate→lock→brief downloaded, including real review time; record pipeline-only and human-only minutes.
- Record device, date, models used, number of founder decisions, and any errors. Report actual minutes; no projections as results. Repeat once to show variance.

## Regression rule
Every fixed bug gets a test (`BUG_TRACKING.md`). `main` must pass unit + API + benchmark E2E.
