# T-015 — Deterministic verification (most important module)
```
Read AGENTS.md, docs/design/VALIDATION_RULES.md (Verification rules), docs/design/FEATURE_WHY_WHAT_HOW.md (F6), docs/quality/TESTING_STRATEGY.md.
Task: implement src/backend/pipeline/verify.py as PURE functions (no I/O, no LLM).
Rules: normalize quote and the participant's interviewee text; verified iff the normalized quote is an exact substring (no fuzzy matching); map back to start/end offsets in scrubbed_text; speaker must be interviewee (or unknown when no labels); quote 5-60 words; set verify_reason in {ok, not_found, wrong_speaker, too_short, too_long}.
Tests (must exist and pass): exact quote verified with correct offsets; paraphrase rejected; planted fake quote rejected 100%; quote from interviewer rejected; quote spanning two turns rejected; curly quotes/double spaces/case differences still verify; quote from participant A attributed to participant B rejected.
Add a pipeline wrapper that updates claims in the DB via repositories. No counting logic here (counting stays in repositories).
Run pytest and show output.
```
