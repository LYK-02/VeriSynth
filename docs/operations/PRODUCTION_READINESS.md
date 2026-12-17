# PRODUCTION READINESS CHECKLIST

Related: `../quality/SECURITY.md`, `OBSERVABILITY.md`, `DEPLOYMENT.md`, `../quality/ACCEPTANCE_CRITERIA.md`.

## Security
- [x] Secret scan clean (repo + history) · [x] `.env` ignored · [x] CORS = real origin (`https://veri-synth-rolr.vercel.app`) · [x] rate limits on · [x] upload caps on · [x] delete + TTL purge verified.
## Reliability
- [x] Failover test passed (mock; live pending host redeploy) · [x] retry stage works · [x] interrupted-run resume works · [x] template brief fallback works.
## Quality
- [ ] A1–A16 acceptance items green on public URL (`https://veri-synth-rolr.vercel.app/`) · [x] E2E green (`14/14`) · [x] axe + keyboard pass (`0` violations).
## Operations
- [x] `/health` and `/usage` working · [x] logs show stages without content · [x] cold-start message in UI.
## Free-model compliance
- [x] No paid key configured anywhere · [ ] AI Disclosure table matches 3 live `/usage` runs (`22,479`-token local pre-brief baseline recorded; post-`T-024` 3-run table pending) · [x] AI-assisted building declared.
## Delivery
- [x] Repo public with README + install steps (`https://github.com/LYK-02/VeriSynth`) · [ ] architecture diagram exported to PNG · [ ] demo video ≤ 3 min uploaded on YouTube/Vimeo (local `out/demo.mp4`, `2:31`, `10.34 MB` verified) · [x] Devpost sections drafted (`../delivery/devpost/`).
## Go/no-go
Go only when every box is ticked or a waiver is logged in `DECISIONS.md` with the owner's name.
