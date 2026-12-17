"""API tests for T-021: all 18 endpoints, Review Gate enforcement, security, and concurrency."""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from src.backend.config import ConfigError, Settings, load_settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db
from src.backend.llm.base import MockProvider, ProviderUnavailableError
from src.backend.llm.router import ProviderRouter, clear_cooldowns
from src.backend.main import create_app
from src.backend.security.ratelimit import SlidingWindowRateLimiter

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
PLANTED_QUOTE = "We spend four hours every single week matching vendor PDFs manually"
BENCHMARK_P01_QUOTE = (
    "We spend four hours every Friday matching supplier PDFs line by line "
    "against NetSuite purchase orders."
)


def _ready_transcript(pid: str, quote: str = PLANTED_QUOTE) -> str:
    return (
        f"Interviewer: Hello {pid}, walk me through your billing workflow.\n"
        f"Participant: {quote}. " + " ".join(["workflow"] * 155)
    )


def _mock_router_factory(settings: Settings):
    """Build deterministic mocked ProviderRouter per worker run without network calls."""

    def _factory(conn: sqlite3.Connection, run_id: str) -> ProviderRouter:
        def _handler(stage: str, _sys: str, user: str) -> str:
            if stage == "extract":
                pid = user.split("participant_id=", 1)[1].split(">>>", 1)[0]
                if pid == "P01":
                    return json.dumps(
                        {
                            "claims": [
                                {
                                    "participant_id": pid,
                                    "claim_type": "pain",
                                    "summary": "Manual PDF matching bottleneck",
                                    "quote": PLANTED_QUOTE,
                                    "hypothesis_ref": "h1",
                                    "stance": "supports",
                                },
                                {
                                    "participant_id": pid,
                                    "claim_type": "paid_signal",
                                    "summary": "Invented fake quote must be unverified",
                                    "quote": (
                                        "This invented quote never appeared in any interview text"
                                    ),
                                    "hypothesis_ref": "h1",
                                    "stance": "supports",
                                },
                            ]
                        }
                    )
                if pid in ("P02", "P03"):
                    return json.dumps(
                        {
                            "claims": [
                                {
                                    "participant_id": pid,
                                    "claim_type": "pain",
                                    "summary": f"Billing delay for {pid}",
                                    "quote": PLANTED_QUOTE,
                                    "hypothesis_ref": "h1",
                                    "stance": "supports",
                                }
                            ]
                        }
                    )
                return json.dumps(
                    {
                        "claims": [
                            {
                                "participant_id": pid,
                                "claim_type": "objection",
                                "summary": f"ERP write-back blocker for {pid}",
                                "quote": PLANTED_QUOTE,
                                "hypothesis_ref": "h1",
                                "stance": "supports",
                            }
                        ]
                    }
                )
            if stage == "cluster":
                claims = json.loads(
                    user.split("<<<BEGIN_VERIFIED_CLAIMS>>>\n", 1)[1].split(
                        "\n<<<END_VERIFIED_CLAIMS>>>", 1
                    )[0]
                )
                t1 = [c["claim_id"] for c in claims if c["participant_id"] in ("P01", "P02")]
                t2 = [c["claim_id"] for c in claims if c["participant_id"] == "P03"]
                t3 = [
                    c["claim_id"]
                    for c in claims
                    if c["participant_id"] not in ("P01", "P02", "P03")
                ]
                themes = []
                if t1:
                    themes.append(
                        {
                            "title": "Manual PO matching",
                            "description": "Hours lost matching PDFs.",
                            "claim_ids": t1,
                        }
                    )
                if t2:
                    themes.append(
                        {
                            "title": "Spreadsheet reconciliation",
                            "description": "Manual formula debugging.",
                            "claim_ids": t2,
                        }
                    )
                if t3:
                    themes.append(
                        {
                            "title": "ERP integration blocker",
                            "description": "Needs direct ERP write-back.",
                            "claim_ids": t3,
                        }
                    )
                return json.dumps({"themes": themes})
            if stage == "brief":
                evidence = json.loads(
                    user.split("<<<BEGIN_APPROVED_EVIDENCE>>>\n", 1)[1].split(
                        "\n<<<END_APPROVED_EVIDENCE>>>", 1
                    )[0]
                )
                total_iv = int(evidence["total_interviewees"])
                if "approved_themes" not in evidence:
                    return json.dumps({"text": f"Reviewed {total_iv} interviews."})
                approved = evidence["approved_themes"]
                weak = [t for t in approved if t["weak"]]
                theme_narrs = {
                    t["theme_id"]: (
                        f"{t['title']} appeared in {t['unique_participants']} of "
                        f"{t['total_interviewees']} interviews ({t['share_percent']}%), "
                        f'e.g. "{t["quotes"][0]["quote"]}".'
                        if t["quotes"]
                        else (
                            f"{t['title']} appeared in {t['unique_participants']} of "
                            f"{t['total_interviewees']} interviews ({t['share_percent']}%)."
                        )
                    )
                    for t in approved
                }
                contradictions_text = (
                    f"{len(weak)} weak theme noted across {total_iv} interviews." if weak else ""
                )
                return json.dumps(
                    {
                        "executive_summary": (
                            f"Reviewed {total_iv} interviews across {len(approved)} approved "
                            "themes."
                        ),
                        "theme_narratives": theme_narrs,
                        "contradictions_summary": contradictions_text,
                    }
                )
            raise AssertionError(f"Unexpected stage: {stage}")

        return ProviderRouter(
            settings, providers=[MockProvider(handler=_handler)], conn=conn, run_id=run_id
        )

    return _factory


@pytest.fixture()
def api_env(tmp_path: Path) -> Iterator[tuple[TestClient, Path, Settings, list[float]]]:
    db_path = tmp_path / "api_test.db"
    clock_now = [1000.0]
    limiter = SlidingWindowRateLimiter(clock_fn=lambda: clock_now[0])
    settings = Settings(
        gemini_api_key="AIzaDummyTestKeyForApiTests0000000000",
        model_extract_primary="mock-extract",
        model_cluster_primary="mock-cluster",
        database_url=str(db_path),
        allowed_origins=("https://verisynth.example",),
    )
    app = create_app(
        settings=settings,
        fixtures_dir=FIXTURES_DIR,
        rate_limiter=limiter,
        router_factory=_mock_router_factory(settings),
    )
    with TestClient(app) as client:
        yield client, db_path, settings, clock_now


def _wait_until_state(
    client: TestClient, run_id: str, headers: dict[str, str], target: set[str]
) -> dict:
    for _ in range(100):
        resp = client.get(f"/api/runs/{run_id}", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        if body["state"] in target:
            return body
        time.sleep(0.02)
    raise AssertionError(f"Run {run_id} did not reach {target}")


def _create_ready_5_run(client: TestClient) -> tuple[str, dict[str, str], list[str]]:
    res = client.post(
        "/api/runs",
        json={
            "hypotheses": ["Teams lose hours reconciling vendor PDFs manually."],
            "consent": True,
            "names_to_scrub": ["Alice Johnson"],
        },
    )
    assert res.status_code == 201
    run_id = res.json()["run_id"]
    headers = {"X-Run-Token": res.json()["token"]}
    interview_ids: list[str] = []
    for idx in range(1, 6):
        up = client.post(
            f"/api/runs/{run_id}/interviews",
            headers=headers,
            json={"text": _ready_transcript(f"P{idx:02d}")},
        )
        assert up.status_code == 201
        interview_ids.append(up.json()["interview_id"])
    return run_id, headers, interview_ids


def test_health_headers_cors_and_startup_fail_fast(tmp_path: Path):
    empty_settings = Settings(database_url=str(tmp_path / "fail.db"))
    empty_app = create_app(
        settings=empty_settings, require_provider=False, validate_on_startup=True
    )
    with pytest.raises(ConfigError) as exc_info:
        with TestClient(empty_app):
            pass
    assert exc_info.value.code == "PROVIDER_UNAVAILABLE"

    settings = Settings(
        gemini_api_key="AIzaDummyKey",
        nvidia_api_key="nvapi-dummy-key",
        model_extract_primary="m1",
        model_nvidia="m2",
        database_url=str(tmp_path / "ok.db"),
        allowed_origins=("https://app.verisynth.example",),
    )
    app = create_app(settings=settings, router_factory=_mock_router_factory(settings))
    with TestClient(app) as client:
        res = client.get("/api/health", headers={"Origin": "https://app.verisynth.example"})
        assert res.status_code == 200
        assert res.json() == {
            "status": "ok",
            "providers": {
                "gemini": True,
                "groq": False,
                "nvidia": True,
                "openrouter": False,
                "ollama": False,
            },
            "version": "0.1.0",
        }
        assert res.headers["X-Content-Type-Options"] == "nosniff"
        assert res.headers["Referrer-Policy"] == "no-referrer"
        assert "default-src" in res.headers["Content-Security-Policy"]
        assert res.headers.get("access-control-allow-origin") == "https://app.verisynth.example"


def test_startup_purge_nested_db_dir_and_cors_trailing_slash(tmp_path: Path):
    nested_db = tmp_path / "nested" / "data" / "verisynth.db"
    settings = load_settings(
        {
            "NVIDIA_API_KEY": "nvapi-dummy-key",
            "MODEL_NVIDIA": "nvidia/nemotron-test",
            "ALLOWED_ORIGINS": "https://app.verisynth.example/ , https://preview.verisynth.example/",
            "DATABASE_URL": str(nested_db),
        }
    )
    assert settings.allowed_origins == (
        "https://app.verisynth.example",
        "https://preview.verisynth.example",
    )

    init_db(nested_db)
    seed_conn = get_connection(nested_db)
    try:
        repositories.create_run(
            seed_conn,
            run_id="expired-on-boot",
            token_hash="hash-expired",
            hypotheses=[("h-exp", "Expired hypothesis text here.")],
            consent_at=datetime.now(UTC).isoformat(),
            ttl_hours=24,
            now=datetime.now(UTC) - timedelta(hours=30),
        )
        repositories.create_run(
            seed_conn,
            run_id="active-on-boot",
            token_hash="hash-active",
            hypotheses=[("h-act", "Active hypothesis text here.")],
            consent_at=datetime.now(UTC).isoformat(),
            ttl_hours=24,
            now=datetime.now(UTC),
        )
    finally:
        seed_conn.close()

    app = create_app(settings=settings, router_factory=_mock_router_factory(settings))
    with TestClient(app) as client:
        res = client.get("/api/health", headers={"Origin": "https://app.verisynth.example"})
        assert res.status_code == 200
        assert res.headers.get("access-control-allow-origin") == "https://app.verisynth.example"

    verify_conn = get_connection(nested_db)
    try:
        assert repositories.get_run(verify_conn, "expired-on-boot") is None
        assert repositories.get_run(verify_conn, "active-on-boot") is not None
    finally:
        verify_conn.close()


def test_run_creation_validation_auth_interviews_and_expiry(api_env):
    client, db_path, _settings, _clock = api_env

    # Consent required & hypothesis validation
    no_consent = client.post(
        "/api/runs",
        json={"hypotheses": ["Valid hypothesis text here"], "consent": False},
    )
    assert no_consent.status_code == 400
    assert no_consent.json()["error"]["code"] == "CONSENT_REQUIRED"

    dup_hyp = client.post(
        "/api/runs",
        json={"hypotheses": ["Same hypothesis", "same hypothesis"], "consent": True},
    )
    assert dup_hyp.status_code == 422
    assert dup_hyp.json()["error"]["code"] == "VALIDATION_ERROR"

    # Valid run creation
    created = client.post(
        "/api/runs",
        json={
            "hypotheses": ["Finance teams waste hours every week on PDFs."],
            "consent": True,
            "names_to_scrub": ["Alice Smith"],
        },
    )
    assert created.status_code == 201
    run_id = created.json()["run_id"]
    token = created.json()["token"]
    headers = {"X-Run-Token": token}

    # Wrong token and unknown run both return RUN_NOT_FOUND (no existence oracle)
    wrong_tok = client.get(f"/api/runs/{run_id}", headers={"X-Run-Token": "wrong-token"})
    missing_run = client.get("/api/runs/does-not-exist", headers={"X-Run-Token": "wrong-token"})
    assert wrong_tok.status_code == 404
    assert wrong_tok.json()["error"]["code"] == "RUN_NOT_FOUND"
    assert missing_run.status_code == 404
    assert missing_run.json()["error"]["code"] == "RUN_NOT_FOUND"

    # Multipart upload scrubs name + rejects binary + rejects duplicate label + deletes before start
    txt_body = (
        "Participant: Alice Smith told me " + PLANTED_QUOTE + " " + " ".join(["work"] * 155)
    ).encode("utf-8")
    up_file = client.post(
        f"/api/runs/{run_id}/interviews",
        headers=headers,
        files={"file": ("notes.txt", txt_body, "text/plain")},
    )
    assert up_file.status_code == 201
    assert up_file.json()["participant_id"] == "P01"
    iid_p01 = up_file.json()["interview_id"]

    # Check scrubbed text persisted in SQLite contains [NAME], not raw PII
    conn = get_connection(db_path)
    try:
        iv = repositories.get_interview(conn, run_id, iid_p01)
        assert iv is not None and "[NAME]" in iv["scrubbed_text"]
        assert "Alice Smith" not in iv["scrubbed_text"]
    finally:
        conn.close()

    # Duplicate label rejected
    dup_label = client.post(
        f"/api/runs/{run_id}/interviews",
        headers=headers,
        json={"text": _ready_transcript("P01"), "participant_label": "P01"},
    )
    assert dup_label.status_code == 422
    assert dup_label.json()["error"]["code"] == "VALIDATION_ERROR"

    # Binary PDF spoofed as .txt rejected
    bad_file = client.post(
        f"/api/runs/{run_id}/interviews",
        headers=headers,
        files={"file": ("evil.txt", b"%PDF-1.5\x00binary", "text/plain")},
    )
    assert bad_file.status_code == 415
    assert bad_file.json()["error"]["code"] == "FILE_TYPE"

    # Start fails with < 5 ready interviews
    not_enough = client.post(f"/api/runs/{run_id}/start", headers=headers)
    assert not_enough.status_code == 400
    assert not_enough.json()["error"]["code"] == "NOT_ENOUGH_INTERVIEWS"

    # Delete uploaded interview returns 204
    del_iv = client.delete(f"/api/runs/{run_id}/interviews/{iid_p01}", headers=headers)
    assert del_iv.status_code == 204

    # Expired run returns 410 RUN_EXPIRED when token matches, 404 when token is wrong
    conn = get_connection(db_path)
    try:
        past = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
        conn.execute("UPDATE runs SET expires_at = ? WHERE id = ?", (past, run_id))
    finally:
        conn.close()
    assert client.get(f"/api/runs/{run_id}", headers=headers).status_code == 410
    assert (
        client.get(f"/api/runs/{run_id}", headers=headers).json()["error"]["code"] == "RUN_EXPIRED"
    )
    assert client.get(f"/api/runs/{run_id}", headers={"X-Run-Token": "bad"}).status_code == 404


def test_review_gate_merge_split_rename_undo_lock_brief_audit_usage_and_delete(api_env):
    client, db_path, _settings, clock = api_env
    run_id, headers, iids = _create_ready_5_run(client)

    # Review & brief fail before processing finishes
    assert (
        client.get(f"/api/runs/{run_id}/review", headers=headers).json()["error"]["code"]
        == "NOT_READY"
    )
    assert (
        client.get(f"/api/runs/{run_id}/brief", headers=headers).json()["error"]["code"]
        == "NOT_LOCKED"
    )

    # Start run -> waits until awaiting_review
    start_res = client.post(f"/api/runs/{run_id}/start", headers=headers)
    assert start_res.status_code == 202
    assert (
        client.post(f"/api/runs/{run_id}/start", headers=headers).json()["error"]["code"]
        == "ALREADY_STARTED"
    )

    # Post-start interview edits blocked with RUN_STARTED
    assert (
        client.delete(f"/api/runs/{run_id}/interviews/{iids[0]}", headers=headers).json()["error"][
            "code"
        ]
        == "RUN_STARTED"
    )

    status_body = _wait_until_state(client, run_id, headers, {"awaiting_review"})
    assert status_body["progress"] == 100
    assert status_body["counts"]["unverified_claims"] == 1

    # Advance fake clock past 1-minute setup write window before review mutations
    clock[0] += 65.0

    # Usage endpoint returns tracked MockProvider calls & tokens
    usage_res = client.get(f"/api/runs/{run_id}/usage", headers=headers)
    assert usage_res.status_code == 200
    assert usage_res.json()["totals"]["calls"] >= 6

    # Brief MUST fail while awaiting_review
    brief_locked = client.get(f"/api/runs/{run_id}/brief", headers=headers)
    assert brief_locked.status_code == 409
    assert brief_locked.json()["error"]["code"] == "NOT_LOCKED"

    review_res = client.get(f"/api/runs/{run_id}/review", headers=headers)
    assert review_res.status_code == 200
    review = review_res.json()
    assert len(review["themes"]) == 3
    assert len(review["unverified"]) == 1
    assert review["unverified"][0]["reason"] == "not_found"

    t_manual = next(t for t in review["themes"] if t["title"] == "Manual PO matching")
    t_sheet = next(t for t in review["themes"] if t["title"] == "Spreadsheet reconciliation")
    t_erp = next(t for t in review["themes"] if t["title"] == "ERP integration blocker")

    # Lock fails with UNDECIDED_THEMES while proposed themes exist
    early_lock = client.post(f"/api/runs/{run_id}/lock", headers=headers, json={})
    assert early_lock.status_code == 409
    assert early_lock.json()["error"]["code"] == "UNDECIDED_THEMES"

    # Optimistic concurrency conflict check
    stale = client.post(
        f"/api/runs/{run_id}/themes/{t_manual['id']}/decision",
        headers=headers,
        json={"action": "approve", "expected_version": 99},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "VERSION_CONFLICT"

    # Idempotent approve -> repeat with same key returns identical payload and 1 decision row
    idem_headers = {**headers, "Idempotency-Key": "approve-manual-1"}
    ok1 = client.post(
        f"/api/runs/{run_id}/themes/{t_manual['id']}/decision",
        headers=idem_headers,
        json={
            "action": "approve",
            "expected_version": t_manual["version"],
            "note": "Verified bottleneck",
        },
    )
    ok2 = client.post(
        f"/api/runs/{run_id}/themes/{t_manual['id']}/decision",
        headers=idem_headers,
        json={
            "action": "approve",
            "expected_version": t_manual["version"],
            "note": "Verified bottleneck",
        },
    )
    assert ok1.status_code == 200 and ok2.status_code == 200
    assert ok1.json() == ok2.json()
    assert ok1.json()["status"] == "approved"
    assert ok1.json()["version"] == t_manual["version"] + 1

    # Undo creates a NEW compensating decision row without deleting approve history
    undo_res = client.post(
        f"/api/runs/{run_id}/themes/{t_manual['id']}/decision",
        headers=headers,
        json={"action": "undo", "expected_version": ok1.json()["version"]},
    )
    assert undo_res.status_code == 200
    assert undo_res.json()["status"] == "proposed"

    # Approve again
    reapprove = client.post(
        f"/api/runs/{run_id}/themes/{t_manual['id']}/decision",
        headers=headers,
        json={"action": "approve", "expected_version": undo_res.json()["version"]},
    )
    assert reapprove.status_code == 200

    # Rename t_sheet
    renamed = client.patch(
        f"/api/runs/{run_id}/themes/{t_sheet['id']}",
        headers=headers,
        json={"title": "Manual spreadsheet checks", "expected_version": t_sheet["version"]},
    )
    assert renamed.status_code == 200
    assert renamed.json()["title"] == "Manual spreadsheet checks"

    # Merge validation: duplicate fails MERGE_INVALID
    bad_merge = client.post(
        f"/api/runs/{run_id}/themes/merge",
        headers=headers,
        json={
            "theme_ids": [t_sheet["id"], t_sheet["id"]],
            "new_title": "Duplicate ids",
            "expected_versions": [renamed.json()["version"], renamed.json()["version"]],
        },
    )
    assert bad_merge.status_code == 422
    assert bad_merge.json()["error"]["code"] == "MERGE_INVALID"

    # Valid merge of t_sheet + t_erp -> creates new merged theme
    merged = client.post(
        f"/api/runs/{run_id}/themes/merge",
        headers=headers,
        json={
            "theme_ids": [t_sheet["id"], t_erp["id"]],
            "new_title": "Manual ops & ERP blocker",
            "expected_versions": {
                t_sheet["id"]: renamed.json()["version"],
                t_erp["id"]: t_erp["version"],
            },
            "note": "Same root cause",
        },
    )
    assert merged.status_code == 200
    merged_theme = merged.json()
    assert merged_theme["unique_participants"] == 3
    assert len(merged_theme["claims"]) == 3

    # Old source theme is no longer active
    stale_src = client.post(
        f"/api/runs/{run_id}/themes/{t_sheet['id']}/decision",
        headers=headers,
        json={"action": "approve", "expected_version": renamed.json()["version"] + 1},
    )
    assert stale_src.status_code == 409
    assert stale_src.json()["error"]["code"] == "THEME_NOT_ACTIVE"

    # Split validation: duplicate claim fails SPLIT_INVALID
    split_claims = [c["id"] for c in merged_theme["claims"]]
    bad_split = client.post(
        f"/api/runs/{run_id}/themes/{merged_theme['id']}/split",
        headers=headers,
        json={
            "groups": [
                {"title": "Group A", "claim_ids": [split_claims[0]]},
                {"title": "Group B", "claim_ids": [split_claims[0]]},
            ],
            "expected_version": merged_theme["version"],
        },
    )
    assert bad_split.status_code == 422
    assert bad_split.json()["error"]["code"] == "SPLIT_INVALID"

    valid_split = client.post(
        f"/api/runs/{run_id}/themes/{merged_theme['id']}/split",
        headers=headers,
        json={
            "groups": [
                {"title": "Split sheet workflows", "claim_ids": [split_claims[0]]},
                {"title": "Split ERP writeback", "claim_ids": split_claims[1:]},
            ],
            "expected_version": merged_theme["version"],
        },
    )
    assert valid_split.status_code == 200
    split_themes = valid_split.json()["themes"]
    assert len(split_themes) == 2

    # Advance fake clock window cleanly for final decisions, lock, and delete
    clock[0] += 65.0

    # Approve one split theme and reject the other
    assert (
        client.post(
            f"/api/runs/{run_id}/themes/{split_themes[0]['id']}/decision",
            headers=headers,
            json={"action": "approve", "expected_version": split_themes[0]["version"]},
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/api/runs/{run_id}/themes/{split_themes[1]['id']}/decision",
            headers=headers,
            json={
                "action": "reject",
                "expected_version": split_themes[1]["version"],
                "note": "Out of scope for v1",
            },
        ).status_code
        == 200
    )

    # Lock review now succeeds (and is idempotent)
    lock_headers = {**headers, "Idempotency-Key": "lock-run-1"}
    locked = client.post(f"/api/runs/{run_id}/lock", headers=lock_headers, json={"note": "Ready"})
    locked_repeat = client.post(
        f"/api/runs/{run_id}/lock", headers=lock_headers, json={"note": "Ready"}
    )
    assert locked.status_code == 200
    assert locked.json() == locked_repeat.json()
    assert locked.json()["state"] == "locked"

    # Undo/decision after lock MUST fail
    post_lock = client.post(
        f"/api/runs/{run_id}/themes/{split_themes[0]['id']}/decision",
        headers=headers,
        json={"action": "undo", "expected_version": 2},
    )
    assert post_lock.status_code == 409

    # Brief succeeds after lock (JSON + Markdown), omits unverified/rejected quotes, marks complete
    brief_json = client.get(f"/api/runs/{run_id}/brief?format=json", headers=headers)
    assert brief_json.status_code == 200
    brief_data = brief_json.json()
    assert brief_data["generated_by"] == "llm_verified"
    assert len(brief_data["approved_themes"]) == 2
    assert len(brief_data["rejected_appendix"]) == 1
    assert brief_data["rejected_appendix"][0]["reason"] == "Out of scope for v1"
    assert "method_note" in brief_data and "thresholds" in brief_data["method_note"]
    assert client.get(f"/api/runs/{run_id}", headers=headers).json()["state"] == "complete"

    brief_md = client.get(f"/api/runs/{run_id}/brief?format=md", headers=headers)
    assert brief_md.status_code == 200
    assert "text/markdown" in brief_md.headers["content-type"]
    assert "## How This Was Verified" in brief_md.text
    assert "## Rejected by Founder (Appendix)" in brief_md.text
    assert "This invented quote" not in brief_md.text

    # Audit log captures every human decision chronologically
    audit = client.get(f"/api/runs/{run_id}/audit?limit=50&offset=0", headers=headers)
    assert audit.status_code == 200
    assert [d["action"] for d in audit.json()["decisions"]] == [
        "approve",
        "undo",
        "approve",
        "rename",
        "merge",
        "split",
        "approve",
        "reject",
        "lock",
    ]

    # Delete run removes all rows across all child tables
    deleted = client.delete(f"/api/runs/{run_id}", headers=headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/runs/{run_id}", headers=headers).status_code == 404

    conn = get_connection(db_path)
    try:
        for table in (
            "runs",
            "hypotheses",
            "interviews",
            "claims",
            "themes",
            "decisions",
            "run_events",
            "llm_usage",
            "briefs",
        ):
            cnt = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert cnt == 0, f"Table {table} retained {cnt} rows after run deletion"
    finally:
        conn.close()


def test_retry_endpoint_demo_benchmark_and_rate_limiting(tmp_path: Path):
    now = [1000.0]
    limiter = SlidingWindowRateLimiter(clock_fn=lambda: now[0])
    settings = Settings(
        gemini_api_key="AIzaDummyKey",
        model_extract_primary="mock",
        database_url=str(tmp_path / "demo_retry.db"),
    )

    fail_first = [True]

    def _flaky_factory(conn: sqlite3.Connection, run_id: str) -> ProviderRouter:
        base_factory = _mock_router_factory(settings)
        if not fail_first[0]:
            return base_factory(conn, run_id)

        def _fail_cluster(stage: str, _sys_p: str, user_p: str) -> str:
            if stage == "extract":
                pid = user_p.split("participant_id=", 1)[1].split(">>>", 1)[0]
                if pid == "P01":
                    return json.dumps(
                        {
                            "claims": [
                                {
                                    "participant_id": "P01",
                                    "claim_type": "pain",
                                    "summary": "Manual PDF matching",
                                    "quote": BENCHMARK_P01_QUOTE,
                                }
                            ]
                        }
                    )
                return json.dumps({"claims": []})
            if stage == "cluster":
                raise ProviderUnavailableError("Temporary outage")
            raise AssertionError(f"Unexpected {stage}")

        return ProviderRouter(
            settings, providers=[MockProvider(handler=_fail_cluster)], conn=conn, run_id=run_id
        )

    app = create_app(
        settings=settings,
        fixtures_dir=FIXTURES_DIR,
        demo_enabled=True,
        rate_limiter=limiter,
        router_factory=_flaky_factory,
    )
    with TestClient(app) as client:
        bench = client.post("/api/demo/benchmark")
        assert bench.status_code == 201
        run_id = bench.json()["run_id"]
        headers = {"X-Run-Token": bench.json()["token"]}

        failed = _wait_until_state(client, run_id, headers, {"failed_retryable"})
        assert failed["failed_stage"] == "cluster"

        # Retry endpoint resumes from cluster and succeeds
        fail_first[0] = False
        retried = client.post(f"/api/runs/{run_id}/retry", headers=headers)
        assert retried.status_code == 202
        assert retried.json()["resume_stage"] == "cluster"
        done = _wait_until_state(client, run_id, headers, {"awaiting_review"})
        assert done["state"] == "awaiting_review"

        # Exceeding 10 create calls/hour triggers 429 RATE_LIMITED with Retry-After
        for _ in range(9):
            resp = client.post("/api/demo/benchmark")
            assert resp.status_code == 201
        throttled = client.post("/api/demo/benchmark")
        assert throttled.status_code == 429
        assert throttled.json()["error"]["code"] == "RATE_LIMITED"
        assert int(throttled.headers["Retry-After"]) >= 1

    # Demo disabled check
    disabled_app = create_app(settings=settings, demo_enabled=False, fixtures_dir=FIXTURES_DIR)
    with TestClient(disabled_app) as disabled_client:
        res = disabled_client.post("/api/demo/benchmark")
        assert res.status_code == 403
        assert res.json()["error"]["code"] == "DEMO_DISABLED"


@respx.mock
def test_status_preserves_provider_beyond_20_events_and_retry_clears_cooldowns(tmp_path: Path):
    clear_cooldowns()
    settings = Settings(
        nvidia_api_key="nvapi-dummy-key",
        model_nvidia="nvidia/nemotron-test",
        database_url=str(tmp_path / "e2e_retry.db"),
    )
    should_fail = [True]

    def _nv_handler(request: httpx.Request) -> httpx.Response:
        if should_fail[0]:
            return httpx.Response(401)
        payload = json.loads(request.content)
        user_msg = payload["messages"][1]["content"]
        if "<<<BEGIN_TRANSCRIPT_DATA participant_id=" in user_msg:
            pid = user_msg.split("participant_id=", 1)[1].split(">>>", 1)[0]
            if pid == "P01":
                content = json.dumps(
                    {
                        "claims": [
                            {
                                "participant_id": "P01",
                                "claim_type": "pain",
                                "summary": "Manual PDF matching",
                                "quote": BENCHMARK_P01_QUOTE,
                            }
                        ]
                    }
                )
            else:
                content = json.dumps({"claims": []})
        else:
            claims = json.loads(
                user_msg.split("<<<BEGIN_VERIFIED_CLAIMS>>>\n", 1)[1].split(
                    "\n<<<END_VERIFIED_CLAIMS>>>", 1
                )[0]
            )
            content = json.dumps(
                {
                    "themes": [
                        {
                            "title": "Invoice matching overhead",
                            "description": "Participants manually reconcile supplier PDFs.",
                            "claim_ids": [c["claim_id"] for c in claims],
                        }
                    ]
                }
            )
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    respx.post("https://integrate.api.nvidia.com/v1/chat/completions").mock(side_effect=_nv_handler)

    try:
        app = create_app(settings=settings, fixtures_dir=FIXTURES_DIR, demo_enabled=True)
        with TestClient(app) as client:
            bench = client.post("/api/demo/benchmark")
            assert bench.status_code == 201
            run_id = bench.json()["run_id"]
            headers = {"X-Run-Token": bench.json()["token"]}

            failed = _wait_until_state(client, run_id, headers, {"failed_retryable"})
            assert failed["failed_stage"] == "extract"
            assert failed["error_code"] == "PROVIDER_UNAVAILABLE"
            assert failed["provider"] == "nvidia"
            assert any("HTTP 401" in ev["message"] for ev in failed["events"])

            should_fail[0] = False
            retried = client.post(f"/api/runs/{run_id}/retry", headers=headers)
            assert retried.status_code == 202
            done = _wait_until_state(client, run_id, headers, {"awaiting_review"})
            assert done["state"] == "awaiting_review"
            assert done["provider"] == "nvidia"
            assert done["counts"]["verified_claims"] == 1
    finally:
        clear_cooldowns()
