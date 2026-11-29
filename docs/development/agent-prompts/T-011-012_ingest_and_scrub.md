# T-011 / T-012 — Ingest, speaker parsing, PII scrub
```
Read AGENTS.md, docs/design/FEATURE_WHY_WHAT_HOW.md (F2, F3), docs/design/VALIDATION_RULES.md, docs/architecture/DATA_FLOW.md, docs/quality/EDGE_CASES.md (E3-E7, E29).
Task: implement src/backend/pipeline/ingest.py and scrub.py plus util/normalize.py and util/chunking.py.
- Ingest: .txt/.vtt/.md/pasted text; UTF-8 decode with latin-1 fallback + warning; reject binary by content sniff; parse speakers ("Interviewer:", "Q:", "Participant:", "A:", VTT cues; unlabeled -> unknown); content-hash duplicate detection; <150 words -> status too_short; participant ids P01.. unique.
- Scrub (runs before ANY network call): emails, phones, URLs, long digit strings, and user-supplied names -> [EMAIL] [PHONE] [URL] [ID] [NAME]; must not alter participant labels; produce turns with start/end char offsets into the scrubbed text.
- Chunking: <= 2,500 tokens (use a simple word-based estimate, document it), never split a turn if avoidable.
- normalize.py: NFKC, lowercase, curly->straight quotes, dash variants -> '-', collapse whitespace, with a position map back to the scrubbed text (needed by verification).
Tests: each PII type removed; listed names removed (case-insensitive, whole word); labels untouched; VTT/Q-A parsing; too_short; duplicate detection; offsets round-trip.
No LLM code. Run pytest and show output.
```
