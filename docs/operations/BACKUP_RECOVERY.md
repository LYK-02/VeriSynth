# BACKUP AND RECOVERY

Related: `DEPLOYMENT.md`, `../memory/MEMORY_PRIVACY.md`, `../quality/EDGE_CASES.md`.

## Philosophy
User data is deliberately ephemeral (24 h TTL), so there is **no user-data backup**. Backing it up would conflict with the privacy design.

## What we do back up
| Asset | How |
|---|---|
| Code + docs | GitHub (public repo) + local clones by both teammates |
| Benchmark fixtures + ground truth | in repo |
| Demo video | original file on both laptops + YouTube/Vimeo |
| Time-Saved trial records (stopwatch sheets, screenshots) | repo `docs/delivery/evidence/` (no secrets) and a second copy offline |
| Devpost text | copy in repo (`docs/delivery/`) before submit |
| Secrets | each teammate keeps keys in a password manager; never in repo |

## Recovery scenarios
| Scenario | Recovery |
|---|---|
| Host wipes disk/restarts | app recreates schema on boot; users reload benchmark |
| Backend host unavailable | redeploy to the alternate host (D-005 runner-up) within ~1 h using the same Docker image |
| Provider key revoked/rate-banned | create new free key; update host secret; failover continues meanwhile |
| Repo force-push accident | restore from teammate clone |
| Demo breaks right before deadline | submit the pre-recorded video (shows full run) + repo; label live link status honestly |

## Drill
Dec 15: redeploy from scratch once to prove the steps.
