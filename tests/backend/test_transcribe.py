"""Tests for T-031: audio upload validation, Whisper transcription, scrubbing, and cleanup."""

from __future__ import annotations

import io
import json
import sqlite3
import struct
import time
import wave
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
from src.backend.llm.base import MockProvider
from src.backend.llm.router import ProviderRouter, clear_cooldowns
from src.backend.main import create_app
from src.backend.pipeline.ingest import IngestError
from src.backend.pipeline.transcribe import (
    MAX_AUDIO_BYTES,
    check_audio_minutes_cap,
    validate_audio_bytes,
)
from src.backend.security.ratelimit import SlidingWindowRateLimiter

SAMPLE_QUOTE = "We spend four hours every single week matching vendor PDFs manually"


def _make_wav_bytes(duration_s: float = 1.0, sample_rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    nframes = max(1, int(duration_s * sample_rate))
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * nframes)
    return buf.getvalue()


def _make_m4a_bytes(duration_s: float = 12.0, timescale: int = 1000) -> bytes:
    mvhd_payload = bytearray(100)
    mvhd_payload[0] = 0
    struct.pack_into(">II", mvhd_payload, 12, timescale, int(duration_s * timescale))
    mvhd = struct.pack(">I", 8 + len(mvhd_payload)) + b"mvhd" + bytes(mvhd_payload)
    moov = struct.pack(">I", 8 + len(mvhd)) + b"moov" + mvhd
    ftyp = struct.pack(">I", 20) + b"ftyp" + b"M4A " + b"\x00" * 8
    return ftyp + moov


def _make_mp3_bytes() -> bytes:
    # ID3v2 header (0 bytes payload) followed by valid MPEG-1 Layer III 128kbps frame sync
    id3 = b"ID3\x03\x00\x00\x00\x00\x00\x00"
    frame_hdr = struct.pack(">I", 0xFFFB9000)
    return id3 + frame_hdr + (b"\x00" * 413)


def _ready_transcript(pid: str, *, include_pii: bool = False) -> str:
    extra = (
        "Contact Alice Vance at alice@example.com or 555-123-4567 about invoice 987654. "
        if include_pii
        else ""
    )
    return (
        f"Interviewer: Describe your weekly invoice routine for {pid}.\n"
        f"Participant: {extra}{SAMPLE_QUOTE}. " + " ".join(["workflow"] * 155)
    )


def _audio_settings(db_path: Path, *, max_audio_minutes_per_run: int = 60) -> Settings:
    return load_settings(
        {
            "GROQ_API_KEY": "test-groq-key",
            "MODEL_EXTRACT_FALLBACK_GROQ": "groq-test-model",
            "MODEL_TRANSCRIBE_GROQ": "whisper-large-v3-turbo",
            "NVIDIA_API_KEY": "test-nvidia-key",
            "MODEL_NVIDIA": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "DATABASE_URL": str(db_path),
            "MAX_AUDIO_MINUTES_PER_RUN": str(max_audio_minutes_per_run),
        }
    )


def _audio_router_factory(settings: Settings):
    def _factory(conn: sqlite3.Connection, run_id: str) -> ProviderRouter:
        def _handler(stage: str, _sys: str, user: str) -> str:
            if stage == "extract":
                pid = user.split("participant_id=", 1)[1].split(">>>", 1)[0]
                return json.dumps(
                    {
                        "claims": [
                            {
                                "participant_id": pid,
                                "claim_type": "pain",
                                "summary": f"Manual matching pain for {pid}",
                                "quote": SAMPLE_QUOTE,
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
                return json.dumps(
                    {
                        "themes": [
                            {
                                "title": "Manual invoice reconciliation",
                                "description": "Weekly manual PDF verification.",
                                "claim_ids": [c["claim_id"] for c in claims],
                            }
                        ]
                    }
                )
            raise AssertionError(f"Unexpected stage {stage}")

        provider = MockProvider(handler=_handler, name="nvidia")
        # Include real GroqProvider (driven by respx mocks) + MockProvider for extract/cluster
        from src.backend.llm.groq import GroqProvider

        groq = GroqProvider(
            api_key=settings.groq_api_key,
            model=settings.model_extract_fallback_groq,
            transcribe_model=settings.model_transcribe_groq,
            tpm_limit=settings.groq_tpm_limit,
        )
        return ProviderRouter(settings, providers=[provider, groq], conn=conn, run_id=run_id)

    return _factory


class _UnlimitedRateLimiter(SlidingWindowRateLimiter):
    def check(self, bucket: str, client_ip: str, limit: int, window_seconds: float) -> int:
        return 0


@pytest.fixture()
def audio_client(tmp_path: Path) -> Iterator[tuple[TestClient, Path, Path]]:
    clear_cooldowns()
    db_path = tmp_path / "audio_test.db"
    audio_dir = tmp_path / "audio_stage"
    init_db(db_path)
    settings = _audio_settings(db_path)
    app = create_app(
        settings=settings,
        demo_enabled=True,
        rate_limiter=_UnlimitedRateLimiter(),
        router_factory=_audio_router_factory(settings),
        audio_dir=audio_dir,
    )
    with TestClient(app) as client:
        yield client, db_path, audio_dir
    clear_cooldowns()


def test_validate_audio_bytes_formats_and_guards() -> None:
    ext_wav, dur_wav = validate_audio_bytes(_make_wav_bytes(2.0), filename="call.wav")
    assert ext_wav == ".wav"
    assert dur_wav == pytest.approx(2.0, abs=0.05)

    ext_m4a, dur_m4a = validate_audio_bytes(_make_m4a_bytes(15.5), filename="call.m4a")
    assert ext_m4a == ".m4a"
    assert dur_m4a == pytest.approx(15.5, abs=0.01)

    ext_mp3, dur_mp3 = validate_audio_bytes(_make_mp3_bytes(), filename="call.mp3")
    assert ext_mp3 == ".mp3"
    assert dur_mp3 is not None and dur_mp3 > 0

    with pytest.raises(IngestError) as exc_pdf:
        validate_audio_bytes(b"%PDF-1.4\nfake", filename="evil.mp3")
    assert exc_pdf.value.code == "FILE_TYPE"

    with pytest.raises(IngestError) as exc_wav:
        validate_audio_bytes(b"RIFF\x00\x00\x00\x00WAVEbad", filename="bad.wav")
    assert exc_wav.value.code == "FILE_TYPE"

    with pytest.raises(IngestError) as exc_big:
        validate_audio_bytes(b"ID3" + b"\x00" * MAX_AUDIO_BYTES, filename="huge.mp3")
    assert exc_big.value.code == "FILE_TOO_LARGE"

    with pytest.raises(IngestError) as exc_cap:
        check_audio_minutes_cap(
            [{"source_type": "audio", "audio_seconds": 3500.0}],
            150.0,
            max_audio_minutes_per_run=60,
        )
    assert exc_cap.value.code == "FILE_TOO_LARGE"


def test_audio_upload_rejected_when_whisper_not_configured(tmp_path: Path) -> None:
    db_path = tmp_path / "no_audio.db"
    init_db(db_path)
    settings = load_settings(
        {
            "NVIDIA_API_KEY": "test-nv",
            "MODEL_NVIDIA": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "DATABASE_URL": str(db_path),
        }
    )
    app = create_app(settings=settings, audio_dir=tmp_path / "audio_stage")
    with TestClient(app) as client:
        created = client.post(
            "/api/runs",
            json={
                "hypotheses": ["Finance teams spend 3+ hours manually reconciling PDFs."],
                "consent": True,
            },
        ).json()
        res = client.post(
            f"/api/runs/{created['run_id']}/interviews",
            headers={"X-Run-Token": created["token"]},
            files={"file": ("p01.wav", _make_wav_bytes(), "audio/wav")},
        )
        assert res.status_code == 415
        assert res.json()["error"]["code"] == "FILE_TYPE"


@respx.mock
def test_audio_end_to_end_transcribe_scrub_and_cleanup(
    audio_client: tuple[TestClient, Path, Path],
) -> None:
    client, db_path, audio_dir = audio_client

    def _whisper_reply(request: httpx.Request) -> httpx.Response:
        # Assert proper audio MIME & return transcript with PII + listed scrub name
        assert (
            b"audio/wav" in request.content
            or b"audio/mpeg" in request.content
            or b"audio/mp4" in request.content
        )
        call_num = getattr(_whisper_reply, "count", 0) + 1
        _whisper_reply.count = call_num  # type: ignore[attr-defined]
        return httpx.Response(
            200,
            json={"text": _ready_transcript(f"P{call_num:02d}", include_pii=(call_num == 1))},
        )

    respx.post("https://api.groq.com/openai/v1/audio/transcriptions").mock(
        side_effect=_whisper_reply
    )

    created = client.post(
        "/api/runs",
        json={
            "hypotheses": ["Finance teams spend 3+ hours manually reconciling PDFs."],
            "consent": True,
            "names_to_scrub": ["Alice Vance"],
        },
    )
    assert created.status_code == 201
    run_id = created.json()["run_id"]
    token = created.json()["token"]
    headers = {"X-Run-Token": token}

    samples = [
        ("p01.wav", _make_wav_bytes(1.5), "audio/wav"),
        ("p02.mp3", _make_mp3_bytes(), "audio/mpeg"),
        ("p03.m4a", _make_m4a_bytes(10.0), "audio/mp4"),
        ("p04.wav", _make_wav_bytes(1.5), "audio/wav"),
        ("p05.wav", _make_wav_bytes(1.5), "audio/wav"),
    ]
    for fname, payload, mime in samples:
        up = client.post(
            f"/api/runs/{run_id}/interviews",
            headers=headers,
            files={"file": (fname, payload, mime)},
        )
        assert up.status_code == 201
        assert up.json()["status"] == "pending"

    assert (audio_dir / run_id).is_dir()
    assert len(list((audio_dir / run_id).iterdir())) == 5

    start = client.post(f"/api/runs/{run_id}/start", headers=headers)
    assert start.status_code == 202

    for _ in range(80):
        status_res = client.get(f"/api/runs/{run_id}", headers=headers)
        assert status_res.status_code == 200
        if status_res.json()["state"] == "awaiting_review":
            break
        time.sleep(0.05)
    else:
        pytest.fail(f"Audio pipeline did not reach awaiting_review: {status_res.json()}")

    # Verify staged audio files were deleted immediately after transcription
    assert not (audio_dir / run_id).exists()

    # Verify PII & user-listed name were scrubbed locally from Whisper output
    conn = get_connection(db_path)
    try:
        rows = repositories.list_interviews(conn, run_id)
        p01 = next(r for r in rows if r["participant_id"] == "P01")
        assert "Alice Vance" not in p01["scrubbed_text"]
        assert "alice@example.com" not in p01["scrubbed_text"]
        assert "555-123-4567" not in p01["scrubbed_text"]
        assert "987654" not in p01["scrubbed_text"]
        assert "[NAME]" in p01["scrubbed_text"]
        assert "[EMAIL]" in p01["scrubbed_text"]
        assert "[PHONE]" in p01["scrubbed_text"]
        assert "[ID]" in p01["scrubbed_text"]
    finally:
        conn.close()

    review = client.get(f"/api/runs/{run_id}/review", headers=headers)
    assert review.status_code == 200
    body = review.json()
    assert body["run"]["total_interviewees"] == 5
    assert body["themes"][0]["unique_participants"] == 5
    assert body["hypotheses"][0]["verdict"] == "supported"

    usage = client.get(f"/api/runs/{run_id}/usage", headers=headers).json()
    assert any(row["stage"] == "transcribe" and row["calls"] == 5 for row in usage["usage"])


@respx.mock
def test_audio_rate_limit_retry_and_delete_cleanup(
    audio_client: tuple[TestClient, Path, Path],
) -> None:
    client, db_path, audio_dir = audio_client
    attempts = {"n": 0}

    def _flaky_whisper(_request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] == 3:
            return httpx.Response(429, headers={"Retry-After": "1"})
        return httpx.Response(200, json={"text": _ready_transcript(f"P{attempts['n']:02d}")})

    respx.post("https://api.groq.com/openai/v1/audio/transcriptions").mock(
        side_effect=_flaky_whisper
    )

    created = client.post(
        "/api/runs",
        json={
            "hypotheses": ["Finance teams spend 3+ hours manually reconciling PDFs."],
            "consent": True,
        },
    ).json()
    run_id = created["run_id"]
    headers = {"X-Run-Token": created["token"]}

    uploaded_ids: list[str] = []
    for idx in range(6):
        up = client.post(
            f"/api/runs/{run_id}/interviews",
            headers=headers,
            files={"file": (f"p{idx+1:02d}.wav", _make_wav_bytes(1.0), "audio/wav")},
        )
        assert up.status_code == 201
        uploaded_ids.append(up.json()["interview_id"])

    # Delete 1 before start -> staged file removed immediately
    del_iv = client.delete(f"/api/runs/{run_id}/interviews/{uploaded_ids[-1]}", headers=headers)
    assert del_iv.status_code == 204
    assert len(list((audio_dir / run_id).iterdir())) == 5

    assert client.post(f"/api/runs/{run_id}/start", headers=headers).status_code == 202
    for _ in range(80):
        st = client.get(f"/api/runs/{run_id}", headers=headers).json()
        if st["state"] == "failed_retryable":
            break
        time.sleep(0.05)
    assert st["state"] == "failed_retryable"
    assert st["failed_stage"] == "transcribe"
    # 2 succeeded (deleted) -> 3 remaining audio files preserved for retry
    assert len(list((audio_dir / run_id).iterdir())) == 3

    clear_cooldowns()
    assert client.post(f"/api/runs/{run_id}/retry", headers=headers).status_code == 202
    for _ in range(80):
        st2 = client.get(f"/api/runs/{run_id}", headers=headers).json()
        if st2["state"] == "awaiting_review":
            break
        time.sleep(0.05)
    assert st2["state"] == "awaiting_review"
    assert not (audio_dir / run_id).exists()


def test_audio_minutes_cap_and_delete_run_cleans_staged_audio(tmp_path: Path) -> None:
    db_path = tmp_path / "cap.db"
    audio_dir = tmp_path / "cap_audio"
    init_db(db_path)
    settings = _audio_settings(db_path, max_audio_minutes_per_run=1)
    app = create_app(
        settings=settings,
        rate_limiter=_UnlimitedRateLimiter(),
        audio_dir=audio_dir,
    )
    with TestClient(app) as client:
        created = client.post(
            "/api/runs",
            json={
                "hypotheses": ["Finance teams spend 3+ hours manually reconciling PDFs."],
                "consent": True,
            },
        ).json()
        run_id = created["run_id"]
        headers = {"X-Run-Token": created["token"]}

        ok1 = client.post(
            f"/api/runs/{run_id}/interviews",
            headers=headers,
            files={"file": ("p01.m4a", _make_m4a_bytes(45.0), "audio/mp4")},
        )
        assert ok1.status_code == 201

        over = client.post(
            f"/api/runs/{run_id}/interviews",
            headers=headers,
            files={"file": ("p02.m4a", _make_m4a_bytes(20.0), "audio/mp4")},
        )
        assert over.status_code == 413
        assert over.json()["error"]["code"] == "FILE_TOO_LARGE"
        assert len(list((audio_dir / run_id).iterdir())) == 1

        # Deleting run deletes staged audio too
        assert client.delete(f"/api/runs/{run_id}", headers=headers).status_code == 204
        assert not (audio_dir / run_id).exists()

        # Expired run TTL purge also cleans staged audio
        created2 = client.post(
            "/api/runs",
            json={
                "hypotheses": ["Finance teams spend 3+ hours manually reconciling PDFs."],
                "consent": True,
            },
        ).json()
        run_id2 = created2["run_id"]
        assert (
            client.post(
                f"/api/runs/{run_id2}/interviews",
                headers={"X-Run-Token": created2["token"]},
                files={"file": ("p01.wav", _make_wav_bytes(1.0), "audio/wav")},
            ).status_code
            == 201
        )
        assert (audio_dir / run_id2).is_dir()

        conn = get_connection(db_path)
        try:
            past = (datetime.now(UTC) - timedelta(hours=1)).isoformat()
            conn.execute("UPDATE runs SET expires_at = ? WHERE id = ?", (past, run_id2))
            conn.commit()
        finally:
            conn.close()

    # Reboot app -> lifespan purge_expired_run_ids deletes staged audio dir
    with TestClient(app):
        assert not (audio_dir / run_id2).exists()


@respx.mock
def test_audio_corrupt_codec_and_too_short_fail_safely_and_clean_audio(
    audio_client: tuple[TestClient, Path, Path],
) -> None:
    client, db_path, audio_dir = audio_client
    call_idx = {"n": 0}

    def _mixed_whisper(_request: httpx.Request) -> httpx.Response:
        call_idx["n"] += 1
        if call_idx["n"] == 1:
            return httpx.Response(400, json={"error": {"message": "corrupt stream"}})
        return httpx.Response(200, json={"text": "Too brief."})

    respx.post("https://api.groq.com/openai/v1/audio/transcriptions").mock(
        side_effect=_mixed_whisper
    )

    created = client.post(
        "/api/runs",
        json={
            "hypotheses": ["Finance teams spend 3+ hours manually reconciling PDFs."],
            "consent": True,
        },
    ).json()
    run_id = created["run_id"]
    headers = {"X-Run-Token": created["token"]}
    for idx in range(5):
        assert (
            client.post(
                f"/api/runs/{run_id}/interviews",
                headers=headers,
                files={"file": (f"p{idx+1:02d}.wav", _make_wav_bytes(1.0), "audio/wav")},
            ).status_code
            == 201
        )

    assert client.post(f"/api/runs/{run_id}/start", headers=headers).status_code == 202
    for _ in range(80):
        st = client.get(f"/api/runs/{run_id}", headers=headers).json()
        if st["state"] == "failed_final":
            break
        time.sleep(0.05)

    assert st["state"] == "failed_final"
    assert st["failed_stage"] == "transcribe"
    assert st["error_code"] == "FILE_TYPE"
    assert not (audio_dir / run_id).exists()

    conn = get_connection(db_path)
    try:
        rows = repositories.list_interviews(conn, run_id)
        statuses = {r["participant_id"]: r["status"] for r in rows}
        assert statuses["P01"] == "failed"
        assert all(statuses[f"P{i:02d}"] == "too_short" for i in range(2, 6))
    finally:
        conn.close()


@respx.mock
def test_groq_whisper_only_config_enables_audio_without_faking_chat_llm(tmp_path: Path) -> None:
    clear_cooldowns()
    with pytest.raises(ConfigError) as exc:
        load_settings({"GROQ_API_KEY": "test-groq", "MODEL_TRANSCRIBE_GROQ": "whisper-large-v3"})
    assert exc.value.code == "PROVIDER_UNAVAILABLE"

    settings = load_settings(
        {
            "NVIDIA_API_KEY": "test-nvidia",
            "MODEL_NVIDIA": "nvidia/nemotron-test",
            "GROQ_API_KEY": "test-groq",
            "MODEL_TRANSCRIBE_GROQ": "whisper-large-v3-turbo",
            "DATABASE_URL": str(tmp_path / "whisper_only.db"),
        }
    )
    assert settings.provider_health_flags()["groq"] is True
    assert settings.provider_health_flags()["nvidia"] is True

    wav_path = tmp_path / "sample.wav"
    wav_path.write_bytes(_make_wav_bytes(0.5))
    respx.post("https://api.groq.com/openai/v1/audio/transcriptions").mock(
        return_value=httpx.Response(200, json={"text": f"Participant: {SAMPLE_QUOTE}"})
    )
    router = ProviderRouter(settings)
    assert SAMPLE_QUOTE in router.transcribe(wav_path)
