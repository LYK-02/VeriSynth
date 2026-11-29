# T-024 / T-025 — Brief generation (with re-verification) and S5/S6
```
Read AGENTS.md, docs/design/FEATURE_WHY_WHAT_HOW.md (F10, F11), docs/architecture/DATA_FLOW.md (stages 9-10), docs/design/UI_UX_SPECIFICATION.md (S5, S6), docs/quality/EDGE_CASES.md (E30).
Task backend: pipeline/brief.py + llm/prompts/brief.md. The LLM receives ONLY approved themes + verdicts + verified quotes and writes narrative. Then code re-checks every quoted string (must be a verified quote) and every number (must match DB). Mismatch -> regenerate that section once, else replace it with a deterministic template section. If all providers fail, produce a fully templated brief. Rejected themes only in an appendix (title + reason). Include a "How this was verified" method note with thresholds. Export .md and .json. Wire GET /brief.
Task frontend: S5 (sections per spec, downloads, print stylesheet) and S6 audit table (filters; CSV export only if time allows).
Tests: brief containing a fabricated quote is rejected and replaced; numbers match DB; NOT_LOCKED before lock; template fallback works with providers mocked down; Playwright download test. Show real output.
```
