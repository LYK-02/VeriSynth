# PERFORMANCE BUDGET

Related: `../planning/TRD.md`, `../architecture/INTEGRATION_SPEC.md`, `OBSERVABILITY.md`.
All numbers are **targets to be measured** on the deployed free-tier stack, then updated here with actuals.

| Metric | Target | Measure |
|---|---|---|
| Benchmark (12 text interviews) to Review Gate | ≤ 4 min | stage timings in `run_events` |
| Ingest + scrub (12 files) | ≤ 5 s | server log |
| Verification of ~200 claims | ≤ 1 s | unit benchmark |
| Review screen API (`GET /review`) | ≤ 500 ms p95 | server log |
| UI action feedback (approve/reject) | ≤ 200 ms (optimistic) | manual/Playwright |
| First load of S1 | ≤ 2.5 s on 4G (excluding cold start) | Lighthouse |
| Cold start message threshold | show after 5 s | UI |

## Token/call budget per 12-interview run (estimate, verify via `/usage`)
- Extraction: ~12–30 calls, ~2.5k input tokens each (chunk cap) + ~1k output.
- Clustering: 1–3 calls, ≤ 15k input tokens depending on claim count (use a provider with larger context; if on Groq, batch by 2,500 tokens).
- Brief: 1–2 calls, ≤ 6k tokens.
- Total: roughly 60–120k tokens, 15–35 calls (**estimate; replace with measured values in the AI Disclosure**).
  - *Local NVIDIA NIM benchmark actual (2026-12-01, `nvidia/nemotron-3.5-lightning-30b-a3b`, 4 parallel extract workers):* **25.53 s** end-to-end (`11` extract calls in ~10 s + `1` cluster call in 15.3 s = `12` calls, `15,702` prompt + `6,777` completion = `22,479` total tokens). Deployed free-host timing still needs measurement on the public host.

## Limits that drive design
Groq free TPM cap → chunking + token bucket; free daily request caps → concurrency cap 3 runs; payload caps in `../design/VALIDATION_RULES.md`.

## Frontend budget
JS ≤ 200 KB gzip on S4; no heavy chart libraries; fonts via `next/font` with `display: swap`.
