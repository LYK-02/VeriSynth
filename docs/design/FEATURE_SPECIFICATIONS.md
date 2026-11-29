# FEATURE SPECIFICATIONS

Related: `PRD.md`, `FEATURE_WHY_WHAT_HOW.md`, `UI_UX_SPECIFICATION.md`, `API_SPECIFICATION.md`, `ACCEPTANCE_CRITERIA.md`.

| ID | Feature | Inputs | Outputs | Depends on | Limits | Screen |
|---|---|---|---|---|---|---|
| F1 | Run setup | 1–3 hypotheses, consent, optional names | run id + token | DB | hypothesis ≤ 240 chars | S2 |
| F2 | Ingestion | .txt .vtt .md, pasted text, (.mp3/.wav/.m4a) | interviews rows | F1 | 5–25 interviews; text ≤ 20,000 words each; audio per `MAX_AUDIO_MINUTES_PER_RUN` | S2 |
| F3 | PII scrub | raw text, names list | scrubbed text, turns | F2 | regex + supplied names only (known limit) | S3 |
| F4 | Transcription | audio | text | Groq Whisper | free-tier audio limits | S3 |
| F5 | Claim extraction | scrubbed chunks, hypotheses | claims (unverified) | LLM router | chunk ≤ 2,500 tokens | S3 |
| F6 | Verification | claims, turns | verified flags, offsets, reasons | F5 | exact normalized substring; quote 5–60 words | S3/S4 |
| F7 | Theme clustering | verified claims | proposed themes | LLM router | 3–12 themes target | S3/S4 |
| F8 | Review Gate | founder actions | decided themes | F7 | all active themes decided to lock | S4 |
| F9 | Hypothesis audit | verified claims, stances | verdicts + numbers | F6 | rules in `VALIDATION_RULES.md` | S4/S5 |
| F10 | Brief + export | approved themes | md/json | F8, F9 | numbers/quotes re-verified in code | S5 |
| F11 | Audit log | all decisions | table/CSV | F8 | append-only | S6 |
| F12 | Benchmark pack | click | demo run | fixtures | synthetic only | S1 |
| F13 | Provider failover | provider errors | continued run | `INTEGRATION_SPEC.md` | order fixed | S3 |

## Cross-feature rules
- F8 cannot be bypassed: `POST /lock` fails with `UNDECIDED_THEMES`; `GET /brief` fails with `NOT_LOCKED`.
- Brief generation (F10) takes only approved themes (and merged results); rejected themes appear only in the appendix.
- Counting happens only in repository functions (`DATABASE_SCHEMA.md` "Derived").
