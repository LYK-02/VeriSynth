"""Self-check validator for the 12-interview synthetic benchmark fixtures (T-016)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FIXTURES_DIR = Path(__file__).resolve().parent
ROOT_DIR = FIXTURES_DIR.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.backend.db.repositories import compute_hypothesis_verdict  # noqa: E402
from src.backend.pipeline.ingest import parse_turns  # noqa: E402

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<!\w)(?:\+\d{1,3}[\s.-]?\(?\d{1,4}\)?[\s.-]?\d{2,4}|\(\d{2,4}\)[\s.-]?\d{3,4}[\s.-]?\d{3,4}|\d{3}-\d{3,4}(?:-\d{4})?)(?!\w)"
)
URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)\S+")
LONG_ID_RE = re.compile(r"(?<!\w)\d{6,}(?!\w)")


def _assert(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


def _check_quote_in_participant(
    quote: str,
    participant_id: str,
    interviewee_texts: dict[str, list[str]],
    context: str,
) -> None:
    words = len(quote.split())
    _assert(5 <= words <= 60, f"{context} ({participant_id}): quote length {words} not in 5..60")
    turns = interviewee_texts.get(participant_id, [])
    _assert(
        any(quote in turn_text for turn_text in turns),
        f"{context} ({participant_id}): quote not exact substring of Participant turn: {quote!r}",
    )


def validate_fixtures() -> dict[str, object]:
    """Validate hypotheses, synthetic P01..P12 transcripts, and expected_counts.json."""
    hyp_data = json.loads((FIXTURES_DIR / "hypotheses.json").read_text(encoding="utf-8"))
    expected = json.loads((FIXTURES_DIR / "expected_counts.json").read_text(encoding="utf-8"))

    hyps = hyp_data.get("hypotheses", [])
    _assert(len(hyps) == 3, f"Expected 3 hypotheses, found {len(hyps)}")
    for hyp in hyps:
        text_len = len(hyp["text"].strip())
        _assert(10 <= text_len <= 240, f"Hypothesis {hyp['id']} length {text_len} out of 10..240")

    benchmark_dir = FIXTURES_DIR / "benchmark"
    too_short_ids = set(expected["too_short_participants"])
    _assert(len(too_short_ids) == 1, f"Expected 1 too_short participant, got {too_short_ids}")

    interviewee_turns: dict[str, list[str]] = {}
    word_counts: dict[str, int] = {}

    for idx in range(1, 13):
        pid = f"P{idx:02d}"
        path = benchmark_dir / f"{pid}.txt"
        _assert(path.is_file(), f"Missing fixture file {path}")
        raw = path.read_text(encoding="utf-8")

        _assert(not EMAIL_RE.search(raw), f"Email pattern detected in {path.name}")
        _assert(not PHONE_RE.search(raw), f"Phone pattern detected in {path.name}")
        _assert(not URL_RE.search(raw), f"URL pattern detected in {path.name}")
        _assert(not LONG_ID_RE.search(raw), f"Long numeric ID detected in {path.name}")

        turns = parse_turns(raw, source_type="text")
        speakers = {t.speaker for t in turns}
        _assert(
            "interviewer" in speakers and "interviewee" in speakers,
            f"{path.name} must contain both Interviewer and Participant turns",
        )
        interviewee_turns[pid] = [t.text for t in turns if t.speaker == "interviewee"]

        wc = len(raw.split())
        word_counts[pid] = wc
        if pid in too_short_ids:
            _assert(wc < 150, f"too_short fixture {pid}.txt has {wc} words (must be < 150)")
        else:
            _assert(250 <= wc <= 600, f"Ready fixture {pid}.txt has {wc} words (expected 250..600)")

    ready_n = expected["ready_interview_count"]
    _assert(ready_n == 12 - len(too_short_ids), "ready_interview_count mismatch")

    themes = expected["themes"]
    _assert(len(themes) == 4, f"Expected 4 seeded themes, found {len(themes)}")
    for theme in themes:
        pids = theme["participant_ids"]
        _assert(len(pids) == len(set(pids)), f"Duplicate participant_id in theme {theme['id']}")
        _assert(
            theme["unique_participants"] == len(pids),
            f"Count mismatch in theme {theme['id']}",
        )
        expected_share = round(len(pids) / ready_n, 4)
        _assert(
            abs(theme["share"] - expected_share) < 1e-4,
            f"Share mismatch in {theme['id']}: {theme['share']} != {expected_share}",
        )
        _assert(
            theme["weak"] == (expected_share < expected["weak_signal_threshold"]),
            f"Weak flag mismatch in {theme['id']}",
        )
        claim_pids: set[str] = set()
        for claim in theme["claims"]:
            _assert(
                claim["participant_id"] not in too_short_ids,
                f"too_short participant referenced in theme {theme['id']}",
            )
            _check_quote_in_participant(
                claim["quote"], claim["participant_id"], interviewee_turns, theme["id"]
            )
            claim_pids.add(claim["participant_id"])
        _assert(claim_pids == set(pids), f"Claim participants != participant_ids in {theme['id']}")

    # Verify repeated pain participant (3 quotes -> 1 unique participant)
    rep = expected["repeated_pain_participant"]
    rep_theme = next(t for t in themes if t["id"] == rep["theme_id"])
    rep_quotes = [c for c in rep_theme["claims"] if c["participant_id"] == rep["participant_id"]]
    _assert(
        len(rep_quotes) == rep["expected_quote_count"],
        f"Expected {rep['expected_quote_count']} repeated quotes for {rep['participant_id']}",
    )

    # Verify 3 polite false signals
    polite = expected["polite_false_signals"]
    _assert(len(polite) == 3, f"Expected 3 polite false signals, found {len(polite)}")
    for item in polite:
        _check_quote_in_participant(
            item["quote"], item["participant_id"], interviewee_turns, "polite_false_signals"
        )

    # Verify similar-name speaker trap
    trap = expected["similar_name_speaker_trap"]
    for pid, label in zip(trap["participants"], trap["labels"], strict=True):
        txt = (benchmark_dir / f"{pid}.txt").read_text(encoding="utf-8")
        _assert(label in txt, f"Speaker trap label {label!r} missing in {pid}.txt")

    # Verify hypothesis counts & verdicts using the canonical repository verdict function
    for hyp in expected["hypotheses"]:
        for claim in hyp["claims"]:
            _check_quote_in_participant(
                claim["quote"], claim["participant_id"], interviewee_turns, hyp["hypothesis_id"]
            )
        verdict_input = [
            {
                "participant_id": c["participant_id"],
                "claim_type": c["claim_type"],
                "stance": c["stance"],
                "verified": 1,
            }
            for c in hyp["claims"]
        ]
        computed = compute_hypothesis_verdict(ready_n, verdict_input)
        for field in ("verdict", "support", "contradict", "soft", "mixed"):
            _assert(
                computed[field] == hyp[field],
                f"{hyp['hypothesis_id']} {field} mismatch: {computed[field]} != {hyp[field]}",
            )

    return {"ready_count": ready_n, "word_counts": word_counts, "themes": len(themes)}


if __name__ == "__main__":
    summary = validate_fixtures()
    print("FIXTURES OK:", json.dumps(summary, sort_keys=True))
