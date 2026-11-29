# SECURITY

Related: `../memory/MEMORY_PRIVACY.md`, `../development/ENVIRONMENT.md`, `../architecture/API_SPECIFICATION.md`.

| Threat | Control |
|---|---|
| Secret leakage (hackathon rule: no keys in repo/video/exports) | env-only keys; `.gitignore` `.env`; secret scan (gitleaks or grep) before every push; blur terminals in video; rotate any exposed key |
| Unauthorized access to a run | 128-bit random run token, hashed at rest, constant-time compare; 404 for wrong token |
| Brute-force / abuse of free quotas | per-IP rate limits, 3 concurrent pipelines, upload caps, run creation cap |
| Malicious uploads | extension + content sniff, size caps, treat as text only, never execute, no archive extraction, filename sanitized (never used as path) |
| Prompt injection from transcripts | transcripts delimited as data; JSON schema validation; counts/quotes/verdicts computed in code; unknown ids dropped |
| XSS | React escaping; render quotes as text; highlight via offsets (no `dangerouslySetInnerHTML`); Markdown brief rendered with sanitizer or as preformatted |
| SQL injection | parameterized queries only |
| CORS/CSRF | CORS allow-list; token in header (no cookies) so CSRF n/a |
| Data exposure in logs | no content logging; log ids/counters only |
| Third-party data policies | consent + disclosure; synthetic demo data |
| Dependency risk | minimal approved list; pin versions; avoid very new releases |
| DoS via huge input | limits in `VALIDATION_RULES.md`, chunk caps, timeouts |
| Insecure transport | HTTPS on hosts only; HSTS where host supports |

## Headers (frontend/backend)
`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, basic CSP (self + API origin + fonts).

## Review checklist before release
No secrets in git history · rate limits on · TTL purge running · delete works · scrub tests pass · CORS set to real origin.
