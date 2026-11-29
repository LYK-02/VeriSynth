# PRODUCTION READINESS CHECKLIST

Related: `../quality/SECURITY.md`, `OBSERVABILITY.md`, `DEPLOYMENT.md`, `../quality/ACCEPTANCE_CRITERIA.md`.

## Security
- [ ] Secret scan clean (repo + history) · [ ] `.env` ignored · [ ] CORS = real origin · [ ] rate limits on · [ ] upload caps on · [ ] delete + TTL purge verified.
## Reliability
- [ ] Failover test passed (mock + live) · [ ] retry stage works · [ ] interrupted-run resume works · [ ] template brief fallback works.
## Quality
- [ ] A1–A16 acceptance items green on public URL · [ ] E2E green · [ ] axe + keyboard pass.
## Operations
- [ ] `/health` and `/usage` working · [ ] logs show stages without content · [ ] cold-start message in UI.
## Free-model compliance
- [ ] No paid key configured anywhere · [ ] AI Disclosure table matches `/usage` numbers · [ ] AI-assisted building declared.
## Delivery
- [ ] Repo public with README + install steps · [ ] architecture diagram exported · [ ] demo video ≤ 3 min on YouTube/Vimeo · [ ] Devpost sections complete (`../delivery/DEMO_GUIDE.md`).
## Go/no-go
Go only when every box is ticked or a waiver is logged in `DECISIONS.md` with the owner's name.
