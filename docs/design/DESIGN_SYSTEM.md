# DESIGN SYSTEM — "Paper Trail"

Related: `UI_UX_SPECIFICATION.md`, `AGENTS.md`. **Agents must not change tokens, fonts, spacing or component styles without a `DECISIONS.md` entry.**

## Concept
An evidence file on paper: calm, serious, trustworthy. Color carries meaning only (verified / weak / rejected).

## Tokens (`src/frontend/styles/tokens.css`)
| Token | Value | Use |
|---|---|---|
| --paper | #FAF8F3 | page background |
| --surface | #FFFFFF | cards |
| --ink | #1C1B19 | text |
| --muted | #6B675F | secondary text (contrast ≥ 4.5:1 on paper) |
| --rule | #E3DED3 | borders, dividers |
| --accent | #1F3A5F | primary buttons, links |
| --highlight | #FFE58A | quote highlight |
| --verified | #2E7D5B | verified/approved |
| --weak | #C98A1B | weak signal (text on it must be --ink) |
| --rejected | #B23A3A | rejected/error |
Dark mode: **not in MVP** (decision D-009).

## Typography
Headings: Source Serif 4 (fallback Georgia, serif), 700, letter-spacing −0.01em. Body: Inter (fallback system-ui), 16–18 px, line-height 1.6. Quotes: Source Serif 4 italic. IDs/labels: JetBrains Mono 12–13 px (e.g., `P07`, `THEME-03`). Scale: 12 / 14 / 16 / 18 / 24 / 32 / 44.

## Spacing and shape
4-px base: 4, 8, 12, 16, 24, 32, 48, 64. Card radius 8, button radius 6, 1-px `--rule` borders, no heavy shadows (only `0 1px 2px rgba(0,0,0,.06)`). Max content width 1100 px; review screen full-width split view.

## Components
- **Button** primary (accent fill, white text), secondary (white, accent border), danger-outline (rejected), approve-outline (verified). Min height 40 px; focus ring 2 px accent offset 2.
- **Badge** Verified (check icon + text), Weak signal (alert icon + text), Rejected (x icon + text), Proposed (neutral). Never color alone.
- **CountBar** segmented bar: filled segments = unique participants, total = interviewees; label "4 / 12 interviewees".
- **QuoteBlock** serif italic quote on `--highlight` background, participant tag top-left in mono, "jump to context" link.
- **ThemeRow** title, count bar, badge, action buttons (Approve / Merge / Split / Rename / Reject).
- **Banner** info (accent tint), warning (weak tint), error (rejected tint), always with icon + text.
- **Stepper** for pipeline stages with states: waiting, running, done, failed.
- **Modal/Drawer** for merge, split, delete confirmation, Responsible AI.
- **Toast** for decisions "Theme approved — Undo" (8 s).

## Motion
≤ 150 ms fades; highlight pulse on verified quote (once). Respect `prefers-reduced-motion`.

## Accessibility
Contrast ≥ 4.5:1; every status has icon + text; full keyboard operation (Tab order follows reading order; Enter/Space on buttons; Esc closes modals); focus trapped in modals; `aria-live="polite"` for progress and toasts; hit targets ≥ 40 px.

## Voice
Plain, precise, short. Always show numbers and sources. No hype words.
