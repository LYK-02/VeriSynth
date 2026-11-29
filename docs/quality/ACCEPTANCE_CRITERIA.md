# ACCEPTANCE CRITERIA

Related: `TESTING_STRATEGY.md`, `../design/FEATURE_SPECIFICATIONS.md`, `../planning/PRD.md`.

## Release gate (all must pass on the **public deployed** URL, in a fresh browser, no login)
- [ ] A1 One click "Try the benchmark" reaches Review Gate in ≤ 4 minutes.
- [ ] A2 Every quote displayed has `verified=1`; a planted fake quote never appears as evidence.
- [ ] A3 Unique-participant counts equal `expected_counts.json` for seeded themes (deterministic test) and are computed in SQL.
- [ ] A4 Weak-signal badge appears for themes with share < 30%.
- [ ] A5 The 3 planted polite false signals never raise a hypothesis to "Supported".
- [ ] A6 `Lock` fails while any theme is `proposed`; `GET /brief` fails before lock.
- [ ] A7 Approve, Reject, Merge, Split (if shipped), Rename each create exactly one audit row with before/after.
- [ ] A8 Undo within 8 s restores prior state and adds an audit row.
- [ ] A9 Failover: with primary provider disabled, the run still completes and UI shows the switch note.
- [ ] A10 Brief downloads as .md and .json; every number/quote in it matches DB.
- [ ] A11 Delete run removes all rows (verify by direct DB check in a test).
- [ ] A12 No paid key needed at runtime; `/usage` shows per-provider calls/tokens.
- [ ] A13 No secret in repo (secret scan clean), network tab, or video.
- [ ] A14 Keyboard-only completion of the benchmark flow; contrast checks pass.
- [ ] A15 S4 usable at 375 px width.
- [ ] A16 A person outside the team completes the benchmark unaided (UX criterion).

## Feature "done" definition
Spec behavior implemented · unit/API tests pass · edge cases from `EDGE_CASES.md` handled · docs/changelog/`MEMORY.md` updated · committed in granular commits & pushed with user approval · demoed on deployed build.

## Submission-complete definition
All items in `../delivery/DEMO_GUIDE.md` checklist ticked.
