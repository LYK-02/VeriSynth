# MEMORY PRIVACY

Related: `MEMORY_SYSTEM.md`, `../quality/SECURITY.md`, `../delivery/DEMO_GUIDE.md` (Responsible AI section).

## Data categories
Interview content may contain personal data of third parties. Hackathon rules say not to use third-party personal data without a valid legal basis and recommend synthetic or public data. **The public demo and benchmark use synthetic interviews only.**

## Controls
- Consent checkbox before any run (text names providers and that free tiers may use inputs).
- PII scrub locally before any API call; raw text/audio discarded after processing.
- Retention: 24 h TTL (configurable); **Delete this run** button anywhere; deletion cascades to all tables.
- Logs contain ids, stages, counts, provider names — never content.
- Run tokens stored hashed; shown once.
- No analytics, no third-party trackers, no cookies beyond none (sessionStorage only).
- Provider disclosure: Gemini free-tier inputs may be used to improve Google products; users are told not to upload sensitive data. Groq/OpenRouter handling per their terms (verify and link in the disclosure).

## User rights (best effort)
Delete anytime in-app; no accounts means no stored identity to export. State limits honestly: scrub is regex + supplied names and can miss names/context clues.

## Retention exceptions
None. Benchmark fixtures live in the repo (synthetic).
