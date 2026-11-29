# KNOWN ISSUES AND LIMITS (honest list — feeds Responsible AI)

Related: `EDGE_CASES.md`, `../memory/MEMORY_PRIVACY.md`, `../delivery/DEMO_GUIDE.md`.

| ID | Limit | Impact | Mitigation |
|---|---|---|---|
| K1 | PII scrub is regex + user-supplied names | unlisted names/context can leak to providers | consent text, synthetic demo data, "do not upload sensitive data" |
| K2 | Exact-match verification rejects valid quotes that the model slightly edited | fewer claims, lower recall | Unverified tray shows them; prompts demand verbatim copy |
| K3 | LLM theme grouping can be wrong or biased by wording | misleading themes | human review gate; show quotes; allow merge/split/reject |
| K4 | Stance/type labels (supports/contradicts/polite) are LLM suggestions | verdict errors at the margin | founder can reject claims/themes; thresholds documented |
| K5 | English only | non-English interviews fail verification | stated limit |
| K6 | Small samples (5–12) give weak statistics | share % is descriptive, not statistical | weak-signal badge; brief says "not statistically significant" |
| K7 | Free-tier limits/model changes | slowdowns or failures | failover, retry, env-driven models |
| K8 | Free hosts: cold starts, ephemeral disk | slow first load; data may vanish | TTL design; one-click benchmark |
| K9 | Speaker diarization not performed for audio | mixed speakers in audio transcripts | text with labels preferred; unknown-speaker mode |
| K10 | Synthetic benchmark ≠ real interviews | results may overstate quality | disclose; test with 1–2 real (consented, scrubbed) sessions if possible |
| K11 | No accounts | anyone with link+token can view | token secrecy, 24 h TTL, delete button |
| K12 | Bias: theme prominence follows who talked most/which phrasing | over-weights verbose participants | unique-participant counts, not claim counts |
