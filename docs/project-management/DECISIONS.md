# DECISIONS

Related: `../../AGENTS.md`, `../architecture/TECH_STACK.md`. Format: ID — decision — reason — status.

## Decided
| ID | Decision | Reason |
|---|---|---|
| D-001 | Build **VeriSynth** (interview synthesis) | Safest to finish; strongest on human-judgment and reliability criteria; Gemini research ranked it #1 (self-scored, so treated as input not proof). Differentiator is the hypothesis audit + code-verified evidence. |
| D-002 | FastAPI + Next.js + SQLite | Team skills, validation with Pydantic, $0 |
| D-003 | No LangGraph in MVP; pause = persisted run state | Fewer dependencies; same human-checkpoint behavior; revisit only if ahead of schedule |
| D-004 | Free providers only; failover Gemini → Groq → NVIDIA → OpenRouter → Ollama | Hackathon rule + reliability |
| D-005 | Deploy backend on **Render free Docker Web Service** (with Vercel Hobby free tier for frontend at `https://veri-synth-rolr.vercel.app/`) | Zero-cost Docker support using root `Dockerfile` + `/api/health` check, automatic `$PORT` binding, and 5 s cold-start UI notice (`useColdStartNotice`); ephemeral `/app/data/verisynth.db` matches 24 h TTL design (decided 2026-12-13; frontend live on Vercel) |
| D-008 | No semantic/long-term memory; "run memory" only | Not needed; reduces privacy risk |
| D-009 | Light theme only ("Paper Trail") | Time |
| D-010 | Choose **SWR** over React Query for client cache & polling | Lightweight bundle (keeps S4 well under 200 KB gzip budget), simple `refreshInterval` polling for S3, zero extra provider boilerplate |
| D-011 | Weak-signal threshold 30%; verdict thresholds in `VALIDATION_RULES.md` | Transparent, tunable, in code |
| D-012 | Public demo = synthetic data only | Hackathon rule on third-party personal data |
| D-015 | Increase provider request timeout (`DEFAULT_TIMEOUT_SECONDS`) from 30 s to 90 s, parallelize claim extraction (`MAX_EXTRACT_WORKERS = 4`), and pass `chat_template_kwargs: {"enable_thinking": false}` for `nvidia/nemotron-3*` models | Nemotron 3.5 hybrid-thinking models emitted ~6k hidden reasoning tokens (~43 s, tripping 30 s timeout); disabling hidden thinking + 4-worker concurrency cut live 12-interview benchmark runtime to ~25.5 s with 12/12 calls OK (`nvidia/nemotron-3.5-lightning-30b-a3b`) |

## Open (need an owner and a date)
| ID | Question | Options | Needed by |
|---|---|---|---|
| D-006 | Ship audio in MVP? | Only if text flow is green by Dec 13 (implemented in `T-031`; awaiting `T-001` Groq Whisper console check) | Dec 13 |
| D-007 | Exact free model ids and current limits per provider | NVIDIA NIM `/v1/models` checked 2026-12-01 (`30` active IDs; selected `nvidia/nemotron-3.5-lightning-30b-a3b`, tested vs `super-vl-120b-a12b`, `bolt-e4b`, `poolside/laguna-xs-2.1`; `nvidia/llama-3.1-nemotron-70b-instruct` returned HTTP 410). Gemini/Groq/OpenRouter console verification still open (`T-001`). | Dec 1 |
| D-013 | Is Ollama fallback worth the setup time? | Only for offline recording of demo | Dec 12 |
| D-014 | Add NVIDIA NIM (free tier, open-weight Nemotron) to failover chain; verify terms, data-use policy, RPM limits (~40 RPM/model), and exact model ids via `/v1/models` | Live `/v1/models` + benchmark verified 2026-12-01 (`nvidia/nemotron-3.5-lightning-30b-a3b` via `.env`); console terms/data-use policy screenshot still open for `build.nvidia.com` (`T-001`) | Dec 1 |

## Assumptions (unverified)
- Groq/Gemini free tiers will allow ~50–100 LLM calls per run within the demo window.
- Free hosts allow ≥ 512 MB RAM and outbound HTTPS to providers.
- Judges may run several benchmark runs; app-level concurrency cap (3) protects free quotas.
- Time-saved targets are hypotheses until the stopwatch trial (T-030) produces real numbers.
- Official deadline is Dec 18 2026 5:00 PM Paris time per the written rules (Devpost's countdown may display a later local time).
