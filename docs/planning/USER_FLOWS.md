# USER FLOWS

Related: `APP_FLOW.md`, `UI_UX_SPECIFICATION.md`, `FEATURE_WHY_WHAT_HOW.md`.

## Flow A — Benchmark (judge path, ≤ 3 min)
1. `/` → **Try the 12-interview benchmark**.
2. App creates a run with preset hypotheses and sample interviews → `/runs/{id}/processing`.
3. Progress shows stages; ends at Review Gate (`/runs/{id}/review`).
4. User rejects the polite-hypothetical theme, merges two duplicates, approves others.
5. **Lock & generate brief** is enabled only when every theme is decided → `/runs/{id}/brief`.
6. Download Markdown/JSON; open Audit Log.

## Flow B — Own interviews
1. `/new`: 1–3 hypotheses (required), upload or paste interviews, participant labels (default P01…), optional names to scrub.
2. Tick consent ("free-tier model providers may process scrubbed text; do not upload sensitive data").
3. Start → processing → review gate → brief.

## Flow C — Recoverable failure
Provider 429 → automatic failover (UI note "Switched to backup model"). All providers fail → run state `failed_retryable`; user presses **Retry stage**.

## Flow D — Return later
Reopen `/runs/{id}?t=<token>` within TTL → resumes at last stage. After TTL → Expired screen with link to start a new run.

## Flow E — Delete data
Any run screen → **Delete this run** → confirm → data removed → `/`.
