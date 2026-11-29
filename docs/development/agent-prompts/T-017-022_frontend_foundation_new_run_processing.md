# T-017 / T-022 — Frontend foundation, S2 New Run, S3 Processing
```
Read AGENTS.md, docs/design/DESIGN_SYSTEM.md, docs/design/UI_UX_SPECIFICATION.md (S2, S3), docs/planning/APP_FLOW.md, docs/design/STATE_MANAGEMENT.md, docs/design/VALIDATION_RULES.md, docs/architecture/API_SPECIFICATION.md.
Task: scaffold Next.js (App Router, TypeScript strict, Tailwind) in src/frontend per PROJECT_STRUCTURE.md.
1. styles/tokens.css with EXACT tokens from DESIGN_SYSTEM.md; map Tailwind theme to them; fonts via next/font (Source Serif 4, Inter, JetBrains Mono). No hard-coded hex in components.
2. components/ui: Button (4 variants), Badge (icon + text), Card, CountBar, QuoteBlock, Banner, Stepper, Modal/Drawer, Toast. Keyboard accessible, focus rings, aria-live where specified.
3. lib/api.ts + lib/types.ts mirroring the API spec and error shape; run id/token in sessionStorage only.
4. Routes: /new (S2) with inline validation exactly per VALIDATION_RULES, consent checkbox, drag-drop + paste tab, per-file errors, disabled Start with a tooltip listing what is missing; /runs/[id]/processing (S3) with Stepper, polling 2s then 4s, provider-switch note, retry/start-over banners, auto-redirect to review.
5. Guards per APP_FLOW.md. Expired/invalid -> /expired.
Test: Playwright for validation + a mocked-API processing flow; axe check on S2. Show real output; screenshot at 375px and 1280px.
Do not build S4 yet.
```
