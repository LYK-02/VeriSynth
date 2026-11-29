# T-016 — Benchmark fixtures and ground truth
```
Read AGENTS.md, docs/planning/PRD.md, docs/design/VALIDATION_RULES.md, docs/quality/TESTING_STRATEGY.md, docs/design/FEATURE_WHY_WHAT_HOW.md (F12).
Task: create fixtures only; NO application code.
1. tests/fixtures/hypotheses.json: 3 hypotheses for one fictional B2B product niche.
2. tests/fixtures/benchmark/P01.txt..P12.txt: synthetic interviews with "Interviewer:" / "Participant:" turns, 250-600 words each, no real people/companies/PII. Seed: 4 themes each voiced by a known set of participants; 3 polite false signals (must NOT count as support); 2 behavioral contradictions; 2 behavioral/paid supporters; 1 similar-name speaker trap; 1 interview < 150 words (too_short); 1 participant repeating the same pain 3 times.
3. tests/fixtures/expected_counts.json written from the PLAN, not from pipeline output: per theme -> title, participant_ids, verbatim quotes copied from the files; per hypothesis -> expected support/contradict/soft; the polite-false-signal quotes; the too_short participant.
4. tests/fixtures/check_fixtures.py: every quote is an exact substring of its participant file; counts match lists; too_short < 150 words; no email/phone patterns. Run it and show output.
5. Update TASK_TRACKER.md (T-016) and CHANGELOG.md.
Do not claim success unless check_fixtures.py passes.
```
