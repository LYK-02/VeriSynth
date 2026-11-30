# DECISIONS

Related: `../../AGENTS.md`, `../architecture/TECH_STACK.md`. Format: ID — decision — reason — status.

## Decided
| ID | Decision | Reason |
|---|---|---|
| D-001 | Build **VeriSynth** (interview synthesis) | Safest to finish; strongest on human-judgment and reliability criteria; Gemini research ranked it #1 (self-scored, so treated as input not proof). Differentiator is the hypothesis audit + code-verified evidence. |
| D-002 | FastAPI + Next.js + SQLite | Team skills, validation with Pydantic, $0 |
| D-003 | No LangGraph in MVP; pause = persisted run state | Fewer dependencies; same human-checkpoint behavior; revisit only if ahead of schedule |
| D-004 | Free providers only; failover Gemini → Groq → NVIDIA → OpenRouter → Ollama | Hackathon rule + reliability |
| D-008 | No semantic/long-term memory; "run memory" only | Not needed; reduces privacy risk |
| D-009 | Light theme only ("Paper Trail") | Time |
| D-010 | Choose **SWR** over React Query for client cache & polling | Lightweight bundle (keeps S4 well under 200 KB gzip budget), simple `refreshInterval` polling for S3, zero extra provider boilerplate |
| D-011 | Weak-signal threshold 30%; verdict thresholds in `VALIDATION_RULES.md` | Transparent, tunable, in code |
| D-012 | Public demo = synthetic data only | Hackathon rule on third-party personal data |

## Open (need an owner and a date)
| ID | Question | Options | Needed by |
|---|---|---|---|
| D-005 | Backend host | Hugging Face Space (Docker) vs Render free; check cold start, disk, always-on policy | Dec 9 |
| D-006 | Ship audio in MVP? | Only if text flow is green by Dec 13 | Dec 13 |
| D-007 | Exact free model ids and current limits per provider | Verify in consoles; record here | Dec 1 |
| D-013 | Is Ollama fallback worth the setup time? | Only for offline recording of demo | Dec 12 |
| D-014 | Add NVIDIA NIM (free tier, open-weight Nemotron) to failover chain; verify terms, data-use policy, RPM limits (~40 RPM/model), and exact model ids via `/v1/models` | Verify in `build.nvidia.com` console before consent text and router integration are finalized | Dec 1 |

## Assumptions (unverified)
- Groq/Gemini free tiers will allow ~50–100 LLM calls per run within the demo window.
- Free hosts allow ≥ 512 MB RAM and outbound HTTPS to providers.
- Judges may run several benchmark runs; app-level concurrency cap (3) protects free quotas.
- Time-saved targets are hypotheses until the stopwatch trial (T-030) produces real numbers.
- Official deadline is Dec 18 2026 5:00 PM Paris time per the written rules (Devpost's countdown may display a later local time).
