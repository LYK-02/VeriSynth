# REVIEW — final audit before submission (use on Dec 15-16)
```
Act as a skeptical reviewer. Read AGENTS.md, docs/quality/ACCEPTANCE_CRITERIA.md, docs/quality/SECURITY.md, docs/operations/PRODUCTION_READINESS.md and the code.
Audit, do not rewrite. For each acceptance item A1-A16 and each PRODUCTION_READINESS box: mark pass/fail/not-run with evidence (command + output, file + line). Specifically try to break: (1) the Review Gate (call lock/brief via API with undecided themes, with another run's token, with a stale expected_version); (2) verification (inject a paraphrased and a fabricated quote); (3) counting (is any count computed outside repositories or by an LLM?); (4) secrets (repo, history, logs, client bundle, network responses); (5) PII (does any prompt contain unscrubbed text?); (6) paid dependency (anything needing a paid key?); (7) prompt injection in a transcript; (8) delete run leaves no rows.
Output: a table of findings with severity S1-S4 (see BUG_TRACKING.md), exact reproduction steps, and a minimal fix suggestion. Do not claim a check passed unless you ran it.
```
