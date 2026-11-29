# T-023 — Review Gate UI (S4, the core screen)
```
Read AGENTS.md, docs/design/UI_UX_SPECIFICATION.md (S4), docs/design/DESIGN_SYSTEM.md, docs/project-management/UPDATE_WORKFLOW.md, docs/design/STATE_MANAGEMENT.md, docs/architecture/API_SPECIFICATION.md (review payload), docs/quality/EDGE_CASES.md (E12, E16-E19, E27).
Task: build /runs/[id]/review exactly as specified: top bar with live "N undecided" and a Lock & generate brief button disabled until 0 undecided; left column hypothesis audit cards + theme list; right evidence panel with QuoteBlocks grouped by participant, context expand (offsets +/- 300 chars), Unverified tray tab; ThemeRow with CountBar "4 / 12", Weak signal badge, Approve / Merge / Split / Rename / Reject; merge modal, split drawer, inline reject reason; optimistic updates with Undo toast (8s) that issues a compensating decision; VERSION_CONFLICT -> refetch + toast; keyboard: arrows select, A approve, R reject, "?" help popover; tablet drawer + mobile full-screen evidence with sticky action bar.
Render quotes as plain text (no dangerouslySetInnerHTML); highlight via offsets. All numbers come from the API payload; never compute counts in the browser.
Tests: Playwright flow reject/merge/approve -> lock enabled only at 0 undecided; double-click does not create duplicate decisions; keyboard-only completion; axe; 375/768/1280 screenshots. Show real output.
```
