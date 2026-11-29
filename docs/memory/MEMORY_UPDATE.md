# MEMORY UPDATE (how stored run state changes)

Related: `MEMORY_SYSTEM.md`, `../project-management/UPDATE_WORKFLOW.md`, `../architecture/DATABASE_SCHEMA.md`.

| Stored item | Created by | Updated by | Outdated/removed when |
|---|---|---|---|
| runs.state | API/pipeline | pipeline stage completion; retry; lock | TTL expiry → `expired` → purge |
| interviews/turns | ingest/scrub | never edited after `ready`; deleted before start only | run deletion/TTL |
| claims | extract | verify stage sets `verified`, offsets; clustering never edits quotes | run deletion/TTL |
| themes | cluster | human decisions (approve/reject/rename/merge/split) | superseded themes marked `merged`/`split`, kept for audit |
| decisions | any human action | **append-only** | cascade on run deletion |
| briefs | brief stage | regenerated only if run re-locked (not supported in MVP) | run deletion |

## Rules
1. Every write goes through repository functions; no ad-hoc SQL in routers.
2. Multi-row changes (merge/split) are single transactions including the `decisions` insert.
3. Pipeline stages are idempotent: re-running a stage first deletes that stage's derived rows for the run.
4. After `locked`, review tables are read-only (server rejects writes).
5. Purge job: on startup and every 30 min, delete runs where `expires_at < now`.
