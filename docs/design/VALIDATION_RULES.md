# VALIDATION RULES

Related: `API_SPECIFICATION.md`, `FEATURE_WHY_WHAT_HOW.md`, `SECURITY.md`. Validate on client for UX **and** on server for truth.

## Input rules
| Field | Rule | Error code |
|---|---|---|
| hypotheses | 1–3 items, each 10–240 chars, trimmed, no duplicates | `VALIDATION_ERROR` |
| consent | must be true | `CONSENT_REQUIRED` |
| names_to_scrub | ≤ 30 names, each 2–60 chars | `VALIDATION_ERROR` |
| file type | .txt .vtt .md (+ .mp3 .wav .m4a if enabled); check extension **and** content sniff (UTF-8 text vs binary) | `FILE_TYPE` |
| file size | text ≤ 1 MB; audio ≤ configured provider limit | `FILE_TOO_LARGE` |
| interviews per run | 5–25 to start; ≤ 25 total | `LIMIT_INTERVIEWS`, `NOT_ENOUGH_INTERVIEWS` |
| interview length | ≥ 150 words else `too_short` | — (status) |
| participant label | `^P\d{2}$` or user label 1–20 safe chars; unique per run | `VALIDATION_ERROR` |
| theme title | 3–80 chars | `VALIDATION_ERROR` |
| decision note | ≤ 280 chars | `VALIDATION_ERROR` |
| merge | ≥ 2 distinct active themes in same run | `MERGE_INVALID` |
| split | ≥ 2 groups, each ≥ 1 claim, claim ids ⊂ theme, no claim in two groups | `SPLIT_INVALID` |
| lock | zero themes in `proposed` | `UNDECIDED_THEMES` |

## Verification rules (claims)
1. Normalize: Unicode NFKC, lowercase, curly→straight quotes, dash variants→`-`, collapse whitespace, strip surrounding quotes.
2. Verified iff normalized quote ⊂ normalized interviewee text of the same participant (exact substring, no fuzzy matching).
3. Quote length 5–60 words; else `too_short`/`too_long`.
4. Speaker must be interviewee (or `unknown` when transcript has no labels).
5. Unverified claims never count and never display as evidence (shown only in the Unverified tray with reason).

## Counting rules
- Unique participants per theme = `COUNT(DISTINCT participant_id)` over verified claims in active themes.
- Share = unique participants / interviews with status `ready`.
- Weak signal: share < 0.30.

## Hypothesis verdict rules (code only)
Per hypothesis H, per participant take the strongest verified signal: `paid_signal`/behavioral support = **support**; `polite_hypothetical` = **soft** (never support); `stance=contradicts` = **contradict**; if a participant has both support and contradict → **mixed** (counted in neither).
Let N = ready interviews, S = supporters, C = contradictors.
- **Supported:** S/N ≥ 0.50 and C/N < 0.20
- **Contradicted:** C/N ≥ 0.30 and C > S
- **Insufficient:** (S+C)/N < 0.30 (weak evidence either way)
- **Mixed:** otherwise
Thresholds are config constants in one file and documented in the brief's method note; change only via `DECISIONS.md`.

## Output validation
LLM JSON validated with Pydantic: required fields, enums, string length caps, ≤ 50 claims per chunk response. Unknown participant ids or claim ids are dropped and logged.
