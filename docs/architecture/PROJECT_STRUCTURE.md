# PROJECT STRUCTURE

Related: `CODING_STANDARDS.md`, `SYSTEM_ARCHITECTURE.md`, `AGENTS.md`.

```
verisynth/
├── README.md  AGENTS.md  CHANGELOG.md  TASK_TRACKER.md  MEMORY.md  .env.example
├── docs/ (planning, architecture, design, development, memory, project-management, quality, operations, delivery)
├── src/
│   ├── backend/
│   │   ├── main.py                 # FastAPI app, CORS, routers
│   │   ├── config.py               # env loading + validation
│   │   ├── api/                    # routers: runs.py, interviews.py, review.py, brief.py, demo.py, health.py
│   │   ├── db/                     # connection.py, schema.sql, repositories.py
│   │   ├── pipeline/               # runner.py, ingest.py, scrub.py, transcribe.py, extract.py,
│   │   │                           # verify.py, cluster.py, audit.py (hypotheses), brief.py
│   │   ├── llm/                    # router.py, base.py, gemini.py, groq.py, openrouter.py, ollama.py,
│   │   │                           # schemas.py (Pydantic), prompts/ (extract.md, cluster.md, brief.md)
│   │   ├── security/               # tokens.py, ratelimit.py, validation.py
│   │   └── util/                   # normalize.py, chunking.py, logging.py
│   └── frontend/
│       ├── app/                    # routes per APP_FLOW.md
│       ├── components/             # ui/ (Button, Badge, Card, CountBar), home/, review/, brief/
│       ├── lib/                    # api.ts, types.ts, store.ts
│       └── styles/                 # tokens.css (from DESIGN_SYSTEM.md), globals.css
├── tests/
│   ├── fixtures/                   # benchmark/*.txt (12), hypotheses.json, expected_counts.json
│   ├── backend/                    # test_verify.py, test_scrub.py, test_counts.py, test_router.py, test_api.py
│   └── e2e/                        # playwright specs: benchmark_flow.spec.ts
└── Dockerfile  docker-compose.yml  (backend image)
```
Rule: one responsibility per file; verification and counting logic lives only in `pipeline/verify.py` and `db/repositories.py`.
