"""Tests for T-020: resumable pipeline runner, benchmark end-to-end counts, and worker cap."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from collections.abc import Callable
from pathlib import Path

import pytest
from src.backend.config import Settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db
from src.backend.llm.base import MockProvider, ProviderUnavailableError
from src.backend.llm.router import ProviderRouter
from src.backend.pipeline.extract import run_extract_stage
from src.backend.pipeline.ingest import ingest_interview
from src.backend.pipeline.runner import (
    PipelineStageError,
    PipelineWorker,
    mark_interrupted_runs,
    run_pipeline,
)

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
SAMPLE_QUOTE = "We spend four hours every single week matching vendor PDFs manually"


def _seed_benchmark_run(conn: sqlite3.Connection, run_id: str) -> None:
    hyps = json.loads((FIXTURES_DIR / "hypotheses.json").read_text(encoding="utf-8"))["hypotheses"]
    repositories.create_run(
        conn,
        run_id=run_id,
        token_hash=repositories.hash_token(f"tok-{run_id}"),
        hypotheses=[(f"{run_id}-{h['id']}", h["text"]) for h in hyps],
        consent_at="2026-11-30T00:00:00+00:00",
        is_demo=True,
    )
    for idx in range(1, 13):
        pid = f"P{idx:02d}"
        raw = (FIXTURES_DIR / "benchmark" / f"{pid}.txt").read_bytes()
        ing = ingest_interview(
            participant_id=pid,
            source_type="text",
            raw_bytes=raw,
            original_name=f"{pid}.txt",
        )
        iid = f"{run_id}-int-{pid}"
        repositories.add_interview(
            conn,
            interview_id=iid,
            run_id=run_id,
            participant_id=ing.participant_id,
            source_type=ing.source_type,
            original_name=ing.original_name,
            scrubbed_text=ing.scrubbed_text,
            word_count=ing.word_count,
            status=ing.status,
        )
        repositories.add_turns(
            conn,
            iid,
            [
                {
                    "id": str(uuid.uuid4()),
                    "idx": t.idx,
                    "speaker": t.speaker,
                    "text": t.text,
                    "start_char": t.start_char,
                    "end_char": t.end_char,
                }
                for t in ing.turns
            ],
        )


def _seed_minimal_ready_run(conn: sqlite3.Connection, run_id: str, count: int = 5) -> None:
    repositories.create_run(
        conn,
        run_id=run_id,
        token_hash=repositories.hash_token(f"tok-{run_id}"),
        hypotheses=[(f"{run_id}-h1", "Finance teams lose hours reconciling invoices manually.")],
        consent_at="2026-11-30T00:00:00+00:00",
    )
    for idx in range(1, count + 1):
        pid = f"P{idx:02d}"
        body = (
            "Interviewer: Describe your weekly billing workflow.\n"
            f"Participant: {SAMPLE_QUOTE}. " + " ".join(["detail"] * 155)
        )
        ing = ingest_interview(
            participant_id=pid,
            source_type="paste",
            pasted_text=body,
            original_name=f"{pid}.txt",
        )
        iid = f"{run_id}-int-{pid}"
        repositories.add_interview(
            conn,
            interview_id=iid,
            run_id=run_id,
            participant_id=ing.participant_id,
            source_type="paste",
            original_name=ing.original_name,
            scrubbed_text=ing.scrubbed_text,
            word_count=ing.word_count,
            status=ing.status,
        )
        repositories.add_turns(
            conn,
            iid,
            [
                {
                    "id": str(uuid.uuid4()),
                    "idx": t.idx,
                    "speaker": t.speaker,
                    "text": t.text,
                    "start_char": t.start_char,
                    "end_char": t.end_char,
                }
                for t in ing.turns
            ],
        )


def _build_benchmark_planted_handler(
    expected: dict,
) -> tuple[Callable[[str, str, str], str], list[str]]:
    """Build MockProvider handler returning expected_counts claims plus one planted fake quote."""
    hyp_lookup: dict[tuple[str, str], tuple[str, str]] = {}
    for hyp in expected["hypotheses"]:
        for item in hyp["claims"]:
            hyp_lookup[(item["participant_id"], item["quote"])] = (
                hyp["hypothesis_id"],
                item["stance"],
            )

    per_pid: dict[str, list[dict]] = {}
    seen_keys: set[tuple[str, str]] = set()

    for theme in expected["themes"]:
        for item in theme["claims"]:
            key = (item["participant_id"], item["quote"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            h_info = hyp_lookup.get(key)
            per_pid.setdefault(item["participant_id"], []).append(
                {
                    "participant_id": item["participant_id"],
                    "claim_type": item["claim_type"],
                    "summary": f"{theme['title']} [{len(seen_keys)}]",
                    "quote": item["quote"],
                    "hypothesis_ref": h_info[0] if h_info else None,
                    "stance": h_info[1] if h_info else None,
                }
            )

    for hyp in expected["hypotheses"]:
        for item in hyp["claims"]:
            key = (item["participant_id"], item["quote"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            per_pid.setdefault(item["participant_id"], []).append(
                {
                    "participant_id": item["participant_id"],
                    "claim_type": item["claim_type"],
                    "summary": f"Hypothesis signal {hyp['hypothesis_id']} [{len(seen_keys)}]",
                    "quote": item["quote"],
                    "hypothesis_ref": hyp["hypothesis_id"],
                    "stance": item["stance"],
                }
            )

    per_pid.setdefault("P01", []).append(
        {
            "participant_id": "P01",
            "claim_type": "paid_signal",
            "summary": "Planted fake quote",
            "quote": (
                "This completely invented quote was never spoken by any participant in our study"
            ),
            "hypothesis_ref": "h2",
            "stance": "supports",
        }
    )

    stages_seen: list[str] = []

    def _handle(stage: str, _system: str, user: str) -> str:
        stages_seen.append(stage)
        if stage == "extract":
            marker = "<<<BEGIN_TRANSCRIPT_DATA participant_id="
            pid = user.split(marker, 1)[1].split(">>>", 1)[0]
            return json.dumps({"claims": per_pid.get(pid, [])})

        if stage == "cluster":
            claims_json = user.split("<<<BEGIN_VERIFIED_CLAIMS>>>\n", 1)[1].split(
                "\n<<<END_VERIFIED_CLAIMS>>>", 1
            )[0]
            claims = json.loads(claims_json)
            buckets: dict[str, list[str]] = {t["title"]: [] for t in expected["themes"]}
            extra_ids: list[str] = []
            for claim in claims:
                summary = claim["summary"]
                matched_title = next(
                    (t["title"] for t in expected["themes"] if t["title"] in summary),
                    None,
                )
                if matched_title:
                    buckets[matched_title].append(claim["claim_id"])
                else:
                    extra_ids.append(claim["claim_id"])
            themes = [
                {"title": title, "description": title, "claim_ids": cids}
                for title, cids in buckets.items()
                if cids
            ]
            if extra_ids:
                themes.append(
                    {
                        "title": "Additional hypothesis evidence",
                        "description": "Verified signals tied solely to hypothesis checks.",
                        "claim_ids": extra_ids,
                    }
                )
            return json.dumps({"themes": themes})

        raise AssertionError(f"Unexpected stage {stage}")

    return _handle, stages_seen


def test_benchmark_end_to_end_reaches_awaiting_review_and_matches_expected_counts(tmp_path: Path):
    expected = json.loads((FIXTURES_DIR / "expected_counts.json").read_text(encoding="utf-8"))
    db_file = tmp_path / "bench_e2e.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        _seed_benchmark_run(conn, "run-bench")
        settings = Settings(gemini_api_key="test-key", model_extract_primary="mock")
        handler, _calls = _build_benchmark_planted_handler(expected)
        mock = MockProvider(handler=handler)
        router = ProviderRouter(settings, providers=[mock], conn=conn, run_id="run-bench")

        transitions: list[tuple[str, str]] = []
        result = run_pipeline(
            conn,
            settings,
            "run-bench",
            router=router,
            on_stage_transition=lambda stg, state: transitions.append((stg, state)),
        )

        assert transitions == [
            ("ingest", "ingesting"),
            ("scrub", "scrubbing"),
            ("extract", "extracting"),
            ("verify", "verifying"),
            ("cluster", "clustering"),
            ("complete", "awaiting_review"),
        ]
        assert result.final_state == "awaiting_review"
        run = repositories.get_run(conn, "run-bench")
        assert run is not None and run["state"] == "awaiting_review"

        # Planted fake quote was stored unverified and never enters themes
        all_claims = repositories.list_claims(conn, "run-bench")
        fake_rows = [c for c in all_claims if "completely invented quote" in c["quote"]]
        assert len(fake_rows) == 1
        assert fake_rows[0]["verified"] == 0
        assert fake_rows[0]["verify_reason"] == "not_found"

        # Every verified ready claim belongs to exactly one active theme
        verified_ready = repositories.list_verified_ready_claims(conn, "run-bench")
        linked = conn.execute("""
            SELECT tc.claim_id, COUNT(*) AS cnt
            FROM theme_claims tc
            JOIN themes t ON t.id = tc.theme_id
            WHERE t.run_id = 'run-bench' AND t.status IN ('proposed', 'approved')
            GROUP BY tc.claim_id
            """).fetchall()
        assert {r["claim_id"]: int(r["cnt"]) for r in linked} == {
            c["id"]: 1 for c in verified_ready
        }

        # Seeded theme counts match expected_counts.json verbatim
        themes_by_title = {t["title"]: t for t in result.audit_result.themes}
        for exp_theme in expected["themes"]:
            actual = themes_by_title[exp_theme["title"]]
            assert actual["unique_participants"] == exp_theme["unique_participants"]
            assert actual["total_interviewees"] == expected["ready_interview_count"]
            assert actual["share"] == pytest.approx(exp_theme["share"], abs=1e-4)
            assert actual["weak"] == exp_theme["weak"]

        # Hypothesis verdicts & counts match expected_counts.json (incl. polite false signals)
        hyps_by_idx = {h["idx"]: h for h in result.audit_result.hypotheses}
        for idx, exp_hyp in enumerate(expected["hypotheses"], start=1):
            actual_hyp = hyps_by_idx[idx]
            for field in ("verdict", "support", "contradict", "soft", "mixed"):
                assert actual_hyp[field] == exp_hyp[field]
    finally:
        conn.close()


def test_failed_and_interrupted_runs_resume_at_failed_stage_without_reextracting(tmp_path: Path):
    db_file = tmp_path / "resume_test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        _seed_minimal_ready_run(conn, "run-resume")
        settings = Settings(gemini_api_key="test-key", model_extract_primary="mock")

        extract_calls = 0

        def _failing_cluster_handler(stage: str, _system: str, user: str) -> str:
            nonlocal extract_calls
            if stage == "extract":
                extract_calls += 1
                pid = user.split("participant_id=", 1)[1].split(">>>", 1)[0]
                return json.dumps(
                    {
                        "claims": [
                            {
                                "participant_id": pid,
                                "claim_type": "pain",
                                "summary": f"Billing pain for {pid}",
                                "quote": SAMPLE_QUOTE,
                                "hypothesis_ref": "h1",
                                "stance": "supports",
                            }
                        ]
                    }
                )
            if stage == "cluster":
                raise ProviderUnavailableError("Simulated cluster outage")
            raise AssertionError(f"Unexpected {stage}")

        router_fail = ProviderRouter(
            settings,
            providers=[MockProvider(handler=_failing_cluster_handler)],
            conn=conn,
            run_id="run-resume",
        )
        with pytest.raises(ProviderUnavailableError):
            run_pipeline(conn, settings, "run-resume", router=router_fail)

        assert extract_calls == 5
        run_mid = repositories.get_run(conn, "run-resume")
        assert run_mid is not None
        assert run_mid["state"] == "failed_retryable"
        assert run_mid["failed_stage"] == "cluster"
        assert run_mid["error_code"] == "PROVIDER_UNAVAILABLE"

        # Now resume on retry: cluster succeeds without re-running extract
        def _recover_cluster_handler(stage: str, _system: str, user: str) -> str:
            if stage == "extract":
                raise AssertionError("Extract must NOT be re-run when resuming from cluster!")
            claims = json.loads(
                user.split("<<<BEGIN_VERIFIED_CLAIMS>>>\n", 1)[1].split(
                    "\n<<<END_VERIFIED_CLAIMS>>>", 1
                )[0]
            )
            return json.dumps(
                {
                    "themes": [
                        {
                            "title": "Manual vendor billing",
                            "description": "Shared bottleneck",
                            "claim_ids": [c["claim_id"] for c in claims],
                        }
                    ]
                }
            )

        router_ok = ProviderRouter(
            settings,
            providers=[MockProvider(handler=_recover_cluster_handler)],
            conn=conn,
            run_id="run-resume",
        )
        resumed = run_pipeline(conn, settings, "run-resume", router=router_ok)
        assert resumed.stages_executed == ("cluster",)
        assert resumed.final_state == "awaiting_review"
        assert resumed.audit_result.themes[0]["unique_participants"] == 5

        # Test server restart mid-stage -> mark_interrupted_runs -> resume from verify
        _seed_minimal_ready_run(conn, "run-int")
        run_extract_calls = 0

        def _ok_handler(stage: str, _system: str, user: str) -> str:
            nonlocal run_extract_calls
            if stage == "extract":
                run_extract_calls += 1
                pid = user.split("participant_id=", 1)[1].split(">>>", 1)[0]
                return json.dumps(
                    {
                        "claims": [
                            {
                                "participant_id": pid,
                                "claim_type": "pain",
                                "summary": "Manual PDF matching",
                                "quote": SAMPLE_QUOTE,
                                "hypothesis_ref": "h1",
                                "stance": "supports",
                            }
                        ]
                    }
                )
            claims = json.loads(
                user.split("<<<BEGIN_VERIFIED_CLAIMS>>>\n", 1)[1].split(
                    "\n<<<END_VERIFIED_CLAIMS>>>", 1
                )[0]
            )
            return json.dumps(
                {
                    "themes": [
                        {
                            "title": "Manual PDFs",
                            "description": "Slow",
                            "claim_ids": [c["claim_id"] for c in claims],
                        }
                    ]
                }
            )

        r_int = ProviderRouter(
            settings,
            providers=[MockProvider(handler=_ok_handler)],
            conn=conn,
            run_id="run-int",
        )
        run_extract_stage(conn, r_int, "run-int")
        assert run_extract_calls == 5
        repositories.update_run_state(conn, "run-int", "verifying")

        marked = mark_interrupted_runs(conn)
        assert marked == ["run-int"]
        mid = repositories.get_run(conn, "run-int")
        assert mid is not None
        assert mid["state"] == "failed_retryable"
        assert mid["failed_stage"] == "verify"
        assert mid["error_code"] == "INTERRUPTED"

        def _resume_verify_only_cluster(stage: str, system: str, user: str) -> str:
            if stage == "extract":
                raise AssertionError("Should resume at verify, not extract!")
            return _ok_handler(stage, system, user)

        r_resume = ProviderRouter(
            settings,
            providers=[MockProvider(handler=_resume_verify_only_cluster)],
            conn=conn,
            run_id="run-int",
        )
        res_int = run_pipeline(conn, settings, "run-int", router=r_resume)
        assert res_int.stages_executed == ("verify", "cluster")
        assert res_int.final_state == "awaiting_review"
    finally:
        conn.close()


def test_in_process_worker_enforces_max_3_concurrent_runs(tmp_path: Path):
    db_file = tmp_path / "worker_cap.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        for i in range(5):
            _seed_minimal_ready_run(conn, f"run-w{i}")
    finally:
        conn.close()

    settings = Settings(gemini_api_key="test-key", model_extract_primary="mock")
    lock = threading.Lock()
    in_flight = 0
    observed_peak = 0
    first_wave_ready = threading.Event()

    def _router_factory(worker_conn: sqlite3.Connection, run_id: str) -> ProviderRouter:
        def _handler(stage: str, _system: str, user: str) -> str:
            nonlocal in_flight, observed_peak
            if stage == "extract":
                pid = user.split("participant_id=", 1)[1].split(">>>", 1)[0]
                if pid == "P01":
                    with lock:
                        in_flight += 1
                        observed_peak = max(observed_peak, in_flight)
                        if in_flight == 3:
                            first_wave_ready.set()
                    first_wave_ready.wait(timeout=2.0)
                    time.sleep(0.05)
                return json.dumps(
                    {
                        "claims": [
                            {
                                "participant_id": pid,
                                "claim_type": "pain",
                                "summary": f"Pain {pid}",
                                "quote": SAMPLE_QUOTE,
                                "hypothesis_ref": "h1",
                                "stance": "supports",
                            }
                        ]
                    }
                )
            with lock:
                in_flight = max(0, in_flight - 1)
            claims = json.loads(
                user.split("<<<BEGIN_VERIFIED_CLAIMS>>>\n", 1)[1].split(
                    "\n<<<END_VERIFIED_CLAIMS>>>", 1
                )[0]
            )
            return json.dumps(
                {
                    "themes": [
                        {
                            "title": "Manual vendor billing",
                            "description": "PDF work",
                            "claim_ids": [c["claim_id"] for c in claims],
                        }
                    ]
                }
            )

        return ProviderRouter(
            settings,
            providers=[MockProvider(handler=_handler)],
            conn=worker_conn,
            run_id=run_id,
        )

    with PipelineWorker(
        db_file, settings, max_concurrent=3, router_factory=_router_factory
    ) as worker:
        for i in range(5):
            worker.submit(f"run-w{i}")

        with pytest.raises(PipelineStageError) as dup_exc:
            worker.submit("run-w0")
        assert dup_exc.value.code == "ALREADY_STARTED"

        results = [worker.wait(f"run-w{i}", timeout=10.0) for i in range(5)]

    assert worker.peak_active == 3
    assert observed_peak <= 3
    assert all(r.final_state == "awaiting_review" for r in results)
    assert worker.active_count == 0
    assert worker.queued_count == 0


def test_pipeline_rejects_under_5_interviews_and_disallows_rerun_after_review(tmp_path: Path):
    db_file = tmp_path / "gates_test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        _seed_minimal_ready_run(conn, "run-short", count=4)
        settings = Settings(gemini_api_key="test-key", model_extract_primary="mock")
        router = ProviderRouter(settings, providers=[MockProvider()], conn=conn, run_id="run-short")

        with pytest.raises(PipelineStageError) as exc_info:
            run_pipeline(conn, settings, "run-short", router=router)
        assert exc_info.value.code == "NOT_ENOUGH_INTERVIEWS"
        failed_run = repositories.get_run(conn, "run-short")
        assert failed_run is not None
        assert failed_run["state"] == "failed_final"

        with pytest.raises(PipelineStageError) as retry_exc:
            run_pipeline(conn, settings, "run-short", router=router)
        assert retry_exc.value.code == "NOT_RETRYABLE"
    finally:
        conn.close()
