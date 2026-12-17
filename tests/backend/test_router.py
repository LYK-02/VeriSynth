"""Tests for T-013 provider router, config validation, NVIDIA NIM, failover, and privacy."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import httpx
import pytest
import respx
from src.backend.config import ConfigError, load_settings
from src.backend.db import repositories
from src.backend.db.connection import get_connection, init_db
from src.backend.llm.base import (
    DEFAULT_TIMEOUT_SECONDS,
    MockProvider,
    ProviderRateLimitError,
    ProviderUnavailableError,
)
from src.backend.llm.nvidia import NvidiaRateLimiter
from src.backend.llm.router import ProviderRouter, build_providers, clear_cooldowns
from src.backend.llm.schemas import (
    ClusterThemesResponse,
    ExtractClaimsResponse,
    parse_and_validate_json,
)


@pytest.fixture(autouse=True)
def _reset_cooldowns() -> None:
    clear_cooldowns()


@pytest.fixture()
def db_conn(tmp_path: Path):
    db_file = tmp_path / "router_test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    try:
        repositories.create_run(
            conn,
            run_id="run-router-1",
            token_hash=repositories.hash_token("tok-1"),
            hypotheses=[("h1", "Founders struggle with manual interview synthesis.")],
            consent_at="2026-11-30T00:00:00+00:00",
        )
        yield conn
    finally:
        conn.close()


def _valid_claims_payload(quote: str = "We spend four hours reconciling invoices.") -> str:
    return json.dumps(
        {
            "claims": [
                {
                    "participant_id": "P01",
                    "claim_type": "pain",
                    "summary": "Manual reconciliation takes hours",
                    "quote": quote,
                    "hypothesis_ref": "h1",
                    "stance": "supports",
                }
            ]
        }
    )


def test_config_validation_and_provider_order() -> None:
    with pytest.raises(ConfigError) as exc:
        load_settings({})
    assert exc.value.code == "PROVIDER_UNAVAILABLE"

    settings_all = load_settings(
        {
            "GEMINI_API_KEY": "test-gemini-key",
            "GROQ_API_KEY": "test-groq-key",
            "NVIDIA_API_KEY": "test-nvidia-key",
            "OPENROUTER_API_KEY": "test-openrouter-key",
            "OLLAMA_BASE_URL": "http://localhost:11434",
            "MODEL_EXTRACT_PRIMARY": "gemini-test-model",
            "MODEL_CLUSTER_PRIMARY": "gemini-cluster-model",
            "MODEL_EXTRACT_FALLBACK_GROQ": "groq-test-model",
            "MODEL_NVIDIA": "nvidia/nemotron-test",
            "MODEL_FALLBACK_OPENROUTER": "openrouter/free-model",
            "MODEL_FALLBACK_OLLAMA": "llama3.2",
        }
    )
    assert settings_all.provider_health_flags() == {
        "gemini": True,
        "groq": True,
        "nvidia": True,
        "openrouter": True,
        "ollama": True,
    }
    assert [p.name for p in build_providers(settings_all)] == [
        "gemini",
        "groq",
        "nvidia",
        "openrouter",
        "ollama",
    ]

    # Missing NVIDIA_API_KEY skips NVIDIA
    settings_no_nvidia = load_settings(
        {
            "GROQ_API_KEY": "test-groq-key",
            "MODEL_EXTRACT_FALLBACK_GROQ": "groq-test-model",
            "OPENROUTER_API_KEY": "test-openrouter-key",
            "MODEL_FALLBACK_OPENROUTER": "openrouter/free-model",
        }
    )
    assert settings_no_nvidia.provider_health_flags()["nvidia"] is False
    assert [p.name for p in build_providers(settings_no_nvidia)] == ["groq", "openrouter"]


@respx.mock
def test_nvidia_used_when_first_available_and_no_secret_logged(
    db_conn, caplog: pytest.LogCaptureFixture
) -> None:
    secret_key = "nvapi-" + "testkey000000000000000"
    settings = load_settings(
        {
            "NVIDIA_API_KEY": secret_key,
            "NVIDIA_BASE_URL": "https://integrate.api.nvidia.com/v1",
            "MODEL_NVIDIA": "nvidia/llama-3.3-nemotron-super-49b-v1",
            "NVIDIA_RPM_LIMIT": "30",
        }
    )
    route = respx.post("https://integrate.api.nvidia.com/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": _valid_claims_payload()}}],
                "usage": {"prompt_tokens": 120, "completion_tokens": 45},
            },
        )
    )
    with caplog.at_level(logging.INFO, logger="verisynth.llm"):
        router = ProviderRouter(settings, conn=db_conn, run_id="run-router-1")
        parsed, meta = router.complete_json(
            "extract",
            "SYSTEM_PROMPT_SENTINEL",
            "USER_TRANSCRIPT_SENTINEL",
            ExtractClaimsResponse,
        )

    assert route.called
    req = route.calls[0].request
    assert req.headers["Authorization"] == f"Bearer {secret_key}"
    sent_body = json.loads(req.content)
    assert sent_body["model"] == "nvidia/llama-3.3-nemotron-super-49b-v1"
    assert "response_format" not in sent_body
    assert meta.provider == "nvidia"
    assert len(parsed.claims) == 1

    # Verify DB usage written and zero secrets/prompts in logs or DB events
    usage = repositories.summarize_llm_usage(db_conn, "run-router-1")
    assert usage[0]["provider"] == "nvidia"
    assert usage[0]["calls"] == 1
    assert secret_key not in caplog.text
    assert "SYSTEM_PROMPT_SENTINEL" not in caplog.text
    assert "USER_TRANSCRIPT_SENTINEL" not in caplog.text


@respx.mock
def test_gemini_429_falls_back_to_groq_and_cooldown_honored(db_conn) -> None:
    now = [100.0]
    settings = load_settings(
        {
            "GEMINI_API_KEY": "test-gemini-key",
            "GROQ_API_KEY": "test-groq-key",
            "MODEL_EXTRACT_PRIMARY": "gemini-free-test",
            "MODEL_EXTRACT_FALLBACK_GROQ": "groq-free-test",
        }
    )
    gem_route = respx.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-free-test:generateContent"
    ).mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "45"}),
            httpx.Response(
                200,
                json={
                    "candidates": [{"content": {"parts": [{"text": _valid_claims_payload()}]}}],
                    "usageMetadata": {"promptTokenCount": 50, "candidatesTokenCount": 20},
                },
            ),
        ]
    )
    groq_route = respx.post("https://api.groq.com/openai/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": _valid_claims_payload()}}],
                "usage": {"prompt_tokens": 55, "completion_tokens": 22},
            },
        )
    )

    router = ProviderRouter(
        settings,
        conn=db_conn,
        run_id="run-router-1",
        clock_fn=lambda: now[0],
        sleep_fn=lambda s: None,
    )
    _, meta1 = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert meta1.provider == "groq"
    assert meta1.switched_from == ("gemini",)
    assert gem_route.call_count == 1
    assert groq_route.call_count == 1

    # Second call while Gemini is cooling down (now=120 < 145) skips Gemini completely
    now[0] = 120.0
    _, meta2 = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert meta2.provider == "groq"
    assert gem_route.call_count == 1

    # After cooldown expires (now=150 > 145), Gemini is used again
    now[0] = 150.0
    _, meta3 = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert meta3.provider == "gemini"
    assert gem_route.call_count == 2

    events = repositories.list_run_events(db_conn, "run-router-1")
    assert any("gemini" in ev["message"].lower() for ev in events)
    assert any("switched to backup model" in ev["message"].lower() for ev in events)


@respx.mock
def test_nvidia_429_falls_through_to_openrouter_and_logs_switch(db_conn) -> None:
    settings = load_settings(
        {
            "NVIDIA_API_KEY": "test-nvidia-key",
            "MODEL_NVIDIA": "nvidia/nemotron-test",
            "OPENROUTER_API_KEY": "test-openrouter-key",
            "MODEL_FALLBACK_OPENROUTER": "meta/llama-free:free",
        }
    )
    respx.post("https://integrate.api.nvidia.com/v1/chat/completions").mock(
        return_value=httpx.Response(429, headers={"Retry-After": "30"})
    )
    respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": _valid_claims_payload()}}],
                "usage": {"prompt_tokens": 80, "completion_tokens": 30},
            },
        )
    )
    router = ProviderRouter(settings, conn=db_conn, run_id="run-router-1")
    _, meta = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert meta.provider == "openrouter"
    assert meta.switched_from == ("nvidia",)

    events = repositories.list_run_events(db_conn, "run-router-1")
    assert any("nvidia" in e["message"].lower() for e in events)
    assert any("openrouter" in e["message"].lower() for e in events)


@respx.mock
def test_invalid_json_repair_retries_then_falls_through(db_conn) -> None:
    settings = load_settings(
        {
            "NVIDIA_API_KEY": "test-nvidia-key",
            "MODEL_NVIDIA": "nvidia/nemotron-test",
            "OPENROUTER_API_KEY": "test-openrouter-key",
            "MODEL_FALLBACK_OPENROUTER": "meta/llama-free:free",
        }
    )
    # Repair succeeds on 2nd retry (3rd attempt) on NVIDIA
    nv_route = respx.post("https://integrate.api.nvidia.com/v1/chat/completions").mock(
        side_effect=[
            httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]}),
            httpx.Response(200, json={"choices": [{"message": {"content": '{"claims": "bad"}'}}]}),
            httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": "```json\n" + _valid_claims_payload() + "\n```"}}
                    ]
                },
            ),
        ]
    )
    router = ProviderRouter(settings, conn=db_conn, run_id="run-router-1")
    parsed, meta = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert meta.provider == "nvidia"
    assert meta.attempts == 3
    assert len(parsed.claims) == 1

    # Now NVIDIA fails all 3 attempts -> falls through to OpenRouter
    clear_cooldowns()
    nv_route.side_effect = [
        httpx.Response(200, json={"choices": [{"message": {"content": "bad-1"}}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": "bad-2"}}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": "bad-3"}}]}),
    ]
    or_route = respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
        return_value=httpx.Response(
            200, json={"choices": [{"message": {"content": _valid_claims_payload()}}]}
        )
    )
    _, meta2 = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert meta2.provider == "openrouter"
    assert meta2.switched_from == ("nvidia",)
    assert or_route.called


@respx.mock
def test_5xx_retries_once_then_falls_back_and_all_fail_raises(db_conn) -> None:
    sleeps: list[float] = []
    settings = load_settings(
        {
            "NVIDIA_API_KEY": "test-nvidia-key",
            "MODEL_NVIDIA": "nvidia/nemotron-test",
            "OLLAMA_BASE_URL": "http://localhost:11434",
            "MODEL_FALLBACK_OLLAMA": "llama3.2",
        }
    )
    nv_route = respx.post("https://integrate.api.nvidia.com/v1/chat/completions").mock(
        return_value=httpx.Response(503)
    )
    ol_route = respx.post("http://localhost:11434/api/chat").mock(
        return_value=httpx.Response(
            200,
            json={
                "message": {"content": _valid_claims_payload()},
                "prompt_eval_count": 40,
                "eval_count": 15,
            },
        )
    )
    router = ProviderRouter(
        settings,
        conn=db_conn,
        run_id="run-router-1",
        sleep_fn=lambda s: sleeps.append(s),
    )
    _, meta = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert nv_route.call_count == 2  # initial + 1 retry after 1s backoff
    assert sleeps == [1.0]
    assert meta.provider == "ollama"
    assert ol_route.called

    # All providers fail -> PROVIDER_UNAVAILABLE
    failing_router = ProviderRouter(
        settings,
        providers=[
            MockProvider(name="p1", responses=[ProviderRateLimitError("p1", 60.0)]),
            MockProvider(name="p2", responses=[ProviderRateLimitError("p2", 60.0)]),
        ],
    )
    with pytest.raises(ProviderUnavailableError) as exc:
        failing_router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert exc.value.code == "PROVIDER_UNAVAILABLE"


def test_nvidia_rate_limiter_delays_calls_beyond_rpm_limit() -> None:
    now = [0.0]
    sleeps: list[float] = []

    def fake_sleep(dt: float) -> None:
        sleeps.append(dt)
        now[0] += dt

    limiter = NvidiaRateLimiter(rpm_limit=2, clock_fn=lambda: now[0], sleep_fn=fake_sleep)
    assert limiter.acquire() == 0.0
    assert limiter.acquire() == 0.0
    waited = limiter.acquire()
    assert waited == 60.0
    assert sleeps == [60.0]


@respx.mock
def test_groq_whisper_transcribe(tmp_path: Path, db_conn) -> None:
    audio_file = tmp_path / "call.mp3"
    audio_file.write_bytes(b"fake-audio-bytes")
    settings = load_settings(
        {
            "GROQ_API_KEY": "test-groq-key",
            "MODEL_EXTRACT_FALLBACK_GROQ": "groq-test-model",
            "MODEL_TRANSCRIBE_GROQ": "whisper-large-v3-turbo",
        }
    )
    respx.post("https://api.groq.com/openai/v1/audio/transcriptions").mock(
        return_value=httpx.Response(200, json={"text": "Participant: Manual exports hurt."})
    )
    router = ProviderRouter(settings, conn=db_conn, run_id="run-router-1")
    transcript = router.transcribe(audio_file)
    assert transcript == "Participant: Manual exports hurt."
    usage = repositories.summarize_llm_usage(db_conn, "run-router-1")
    assert usage[0]["stage"] == "transcribe"
    assert usage[0]["provider"] == "groq"


def test_default_timeout_propagated_to_provider_complete(db_conn) -> None:
    observed_timeouts: list[float] = []

    class _TimeoutSpyProvider(MockProvider):
        def complete(
            self,
            stage: str,
            system: str,
            user: str,
            *,
            timeout_s: float = DEFAULT_TIMEOUT_SECONDS,
        ):
            observed_timeouts.append(timeout_s)
            return super().complete(stage, system, user, timeout_s=timeout_s)

    assert DEFAULT_TIMEOUT_SECONDS == 90.0
    spy = _TimeoutSpyProvider(responses=[_valid_claims_payload()])
    router = ProviderRouter(
        load_settings(
            {"NVIDIA_API_KEY": "test-nv", "MODEL_NVIDIA": "nvidia/nemotron-3.5-bolt-e4b"}
        ),
        providers=[spy],
        conn=db_conn,
        run_id="run-router-1",
    )
    router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert observed_timeouts == [90.0]


def test_schema_normalizes_string_null_and_think_wrappers() -> None:
    raw = (
        "<think>internal reasoning</think>\n"
        "Here is the extracted JSON:\n"
        "```json\n"
        + json.dumps(
            {
                "claims": [
                    {
                        "participant_id": "P03",
                        "claim_type": " PAIN ",
                        "summary": "Matching PDFs wastes time",
                        "quote": "We spend four hours reconciling invoices every week.",
                        "hypothesis_ref": "null",
                        "stance": "null",
                    }
                ]
            }
        )
        + "\n```"
    )
    parsed = parse_and_validate_json(raw, ExtractClaimsResponse)
    assert len(parsed.claims) == 1
    assert parsed.claims[0].claim_type == "pain"
    assert parsed.claims[0].hypothesis_ref is None
    assert parsed.claims[0].stance is None

    cluster_raw = json.dumps(
        {
            "themes": [
                {
                    "title": "  " + ("A" * 90),
                    "description": "Long description " + ("word " * 100),
                    "claim_ids": ["c1"],
                }
            ]
        }
    )
    cluster_parsed = parse_and_validate_json(cluster_raw, ClusterThemesResponse)
    assert len(cluster_parsed.themes[0].title) == 80
    assert len(cluster_parsed.themes[0].description) == 400


@respx.mock
def test_nvidia_nemotron_3_disables_hidden_thinking_only_for_nemotron_3(db_conn) -> None:
    nv_route = respx.post("https://integrate.api.nvidia.com/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": _valid_claims_payload()}}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 25},
            },
        )
    )
    nemotron3_settings = load_settings(
        {
            "NVIDIA_API_KEY": "nvapi-test",
            "MODEL_NVIDIA": "nvidia/nemotron-3.5-lightning-30b-a3b",
        }
    )
    router1 = ProviderRouter(nemotron3_settings, conn=db_conn, run_id="run-router-1")
    router1.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    sent_nv3 = json.loads(nv_route.calls[0].request.content)
    assert sent_nv3["chat_template_kwargs"] == {"enable_thinking": False}

    other_settings = load_settings(
        {
            "NVIDIA_API_KEY": "nvapi-test",
            "MODEL_NVIDIA": "poolside/laguna-xs-2.1",
        }
    )
    router2 = ProviderRouter(other_settings, conn=db_conn, run_id="run-router-1")
    router2.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    sent_other = json.loads(nv_route.calls[1].request.content)
    assert "chat_template_kwargs" not in sent_other


def test_key_without_model_is_unhealthy_and_quotes_stripped(db_conn) -> None:
    secret_key = "nvapi-" + "onlykey00000000000000"
    with pytest.raises(ConfigError) as exc:
        load_settings({"NVIDIA_API_KEY": secret_key})
    assert exc.value.code == "PROVIDER_UNAVAILABLE"
    assert "MODEL_NVIDIA" in exc.value.message
    assert secret_key not in exc.value.message

    unpaired = load_settings(
        {"NVIDIA_API_KEY": secret_key},
        require_provider=False,
    )
    assert unpaired.provider_health_flags()["nvidia"] is False
    assert build_providers(unpaired) == []

    quoted = load_settings(
        {
            "NVIDIA_API_KEY": f'"{secret_key}"',
            "MODEL_NVIDIA": "'nvidia/nemotron-test'",
        }
    )
    assert quoted.nvidia_api_key == secret_key
    assert quoted.model_nvidia == "nvidia/nemotron-test"
    assert quoted.provider_health_flags()["nvidia"] is True

    empty_router = ProviderRouter(unpaired, conn=db_conn, run_id="run-router-1")
    with pytest.raises(ProviderUnavailableError) as router_exc:
        empty_router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert "MODEL_NVIDIA" in router_exc.value.message
    assert secret_key not in router_exc.value.message
    events = repositories.list_run_events(db_conn, "run-router-1")
    assert any("no runnable llm providers" in ev["message"].lower() for ev in events)


@respx.mock
def test_single_provider_429_recovers_after_short_cooldown_and_retries(db_conn) -> None:
    sleeps: list[float] = []
    settings = load_settings(
        {
            "GEMINI_API_KEY": "test-gemini-key",
            "MODEL_EXTRACT_PRIMARY": "gemini-2.5-flash",
        }
    )
    gem_route = respx.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    ).mock(
        side_effect=[
            httpx.Response(429),
            httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {"thought": True, "text": "internal thought before json"},
                                    {"text": _valid_claims_payload()},
                                ]
                            }
                        }
                    ],
                    "usageMetadata": {"promptTokenCount": 40, "candidatesTokenCount": 20},
                },
            ),
        ]
    )
    router = ProviderRouter(
        settings,
        conn=db_conn,
        run_id="run-router-1",
        sleep_fn=lambda s: sleeps.append(s),
    )
    parsed, meta = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert gem_route.call_count == 2
    assert sleeps == [8.0]
    assert meta.provider == "gemini"
    assert meta.switched_from == ()
    assert len(parsed.claims) == 1


@respx.mock
def test_http_404_cools_broken_provider_and_logs_model_hint(db_conn) -> None:
    settings = load_settings(
        {
            "NVIDIA_API_KEY": "test-nvidia-key",
            "MODEL_NVIDIA": "nvidia/retired-model",
            "OPENROUTER_API_KEY": "test-openrouter-key",
            "MODEL_FALLBACK_OPENROUTER": "meta/llama-free:free",
        }
    )
    nv_route = respx.post("https://integrate.api.nvidia.com/v1/chat/completions").mock(
        return_value=httpx.Response(404)
    )
    or_route = respx.post("https://openrouter.ai/api/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={"choices": [{"message": {"content": _valid_claims_payload()}}]},
        )
    )
    router = ProviderRouter(settings, conn=db_conn, run_id="run-router-1")
    _, meta1 = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    _, meta2 = router.complete_json("extract", "sys", "usr", ExtractClaimsResponse)
    assert meta1.provider == "openrouter"
    assert meta2.provider == "openrouter"
    assert nv_route.call_count == 1
    assert or_route.call_count == 2
    events = repositories.list_run_events(db_conn, "run-router-1")
    assert any("HTTP 404" in ev["message"] and "MODEL_*" in ev["message"] for ev in events)


def test_parse_and_validate_json_strips_leading_prose_without_fences() -> None:
    raw = "Sure, here is the verified JSON output:\n" + _valid_claims_payload() + "\nEnd."
    parsed = parse_and_validate_json(raw, ExtractClaimsResponse)
    assert len(parsed.claims) == 1
