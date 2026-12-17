# DEMO GUIDE AND DEVPOST SUBMISSION

Related: `../quality/ACCEPTANCE_CRITERIA.md`, `../quality/TESTING_STRATEGY.md`, `../quality/KNOWN_ISSUES.md`, `../operations/OBSERVABILITY.md`.
Drafted Devpost assets (`T-033`): `docs/delivery/devpost/` (`project_page.md`, `architecture_diagram.md`, `ai_disclosure.md`, `time_saved_report.md`, `human_judgment.md`, `responsible_ai.md`, `submission_checklist.md`).
Hackathon: HETIC AI Agents for Founders Challenge 2026 — official deadline **Dec 18, 2026, 5:00 PM Paris time (9:30 PM IST)**; plan to submit **Dec 17**.

## Required Devpost items → where we get them
| Requirement | Source in this repo |
|---|---|
| English project page | write from `README.md` + `PRD.md` |
| Demo video ≤ 3 min, YouTube/Vimeo, complete run **including the human checkpoint** | script below |
| Free way for judges to test | Live app (<https://veri-synth-rolr.vercel.app/>) + "Try the 12-interview benchmark" (no login) |
| Public repo with install instructions | GitHub; README + `ENVIRONMENT.md` |
| Architecture diagram | export Mermaid in `SYSTEM_ARCHITECTURE.md` to image |
| **AI Disclosure Statement**: every model/provider/tool, role, plan (free/open-weight), tokens/calls per run | table below + `/usage` output |
| **Time-Saved Report**: before/after with measured or reasonably estimated saving | stopwatch trial (`TESTING_STRATEGY.md`) — real numbers only |
| **Human Judgment section** | below |
| **Responsible AI section**: data, privacy, limitations, bias, failure cases | `MEMORY_PRIVACY.md` + `KNOWN_ISSUES.md` |
| Declaration of AI-assisted building | list coding assistants used, how, where |
| No secrets | secret scan + review of video frames |

## Video script (target 2:45)
0:00 Problem (15 s): "12 interviews, hours of re-reading, chatbots that miscount." 
0:15 Upload/benchmark + 2 hypotheses (20 s).
0:35 Pipeline progress; mention scrub, verify, free models (20 s).
0:55 **Review Gate** (75 s): open a theme "4/12", show highlighted quotes; **reject a polite hypothetical**; merge two duplicates; see a weak-signal badge; hypothesis verdict "Contradicted".
2:10 Lock → brief → audit log (25 s).
2:35 Time saved (measured numbers) + free-model note (10 s).
Rules: no keys on screen; zoom UI to 125%; captions on; show `https://veri-synth-rolr.vercel.app/`. Local render ready at `out/demo.mp4` (`2:31`, `10.34 MB`).

## Human Judgment section (draft)
The agent extracts, verifies and groups evidence. The founder decides which themes are real, which are noise, how to merge/split, and whether their hypotheses survive. The agent cannot produce the brief until every theme is decided. Rejected themes and every edit are logged. Why: AI should speed up reading, not replace the judgment about what customers meant.

## AI Disclosure table (fill with real values from `/usage`)
| Model/tool | Provider | Role | Plan | Est. calls/run | Est. tokens/run |
|---|---|---|---|---|---|
| (verified id) | Google AI Studio | extraction, clustering, brief | free tier | | |
| (verified id) | Groq | fallback LLM | free tier | | |
| whisper (verified id) | Groq | transcription (optional) | free tier | | |
| (verified id) | NVIDIA NIM (`build.nvidia.com`) | fallback LLM (open-weight Nemotron) | free tier | | |
| (verified id) | OpenRouter `:free` | fallback | free | | |
| (optional) | Ollama local | offline fallback | open-weight | | |
| Coding assistants used while building | (list) | code/docs drafting | (declare plan used while *building*; allowed but must be declared) | n/a | n/a |

## Responsible AI section (draft outline)
Data: synthetic benchmark; user uploads deleted ≤ 24 h. Privacy: local scrub, consent, provider caveats. Limits/bias/failures: `KNOWN_ISSUES.md` K1–K12. Failure modes seen in testing: record real ones from `BUG_TRACKING.md`.

## Final submission checklist (Dec 17)
- [ ] Video public + plays logged-out · [ ] repo public (`https://github.com/LYK-02/VeriSynth`), README tested on a clean machine · [ ] deployed link (`https://veri-synth-rolr.vercel.app/`) works in private window · [ ] all Devpost sections pasted · [ ] team members added on Devpost · [ ] screenshots of submission confirmation · [ ] keep app up until Jan 8, 2027.
