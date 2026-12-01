"""Environment loading and startup validation (secrets and model IDs from env only)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

DEFAULT_NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"


class ConfigError(Exception):
    """Raised when required startup environment configuration is missing or invalid."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class Settings:
    """Runtime settings read strictly from environment variables."""

    gemini_api_key: str = ""
    groq_api_key: str = ""
    nvidia_api_key: str = ""
    openrouter_api_key: str = ""
    ollama_base_url: str = ""

    nvidia_base_url: str = DEFAULT_NVIDIA_BASE_URL

    model_extract_primary: str = ""
    model_cluster_primary: str = ""
    model_extract_fallback_groq: str = ""
    model_nvidia: str = ""
    model_fallback_openrouter: str = ""
    model_fallback_ollama: str = ""
    model_transcribe_groq: str = ""

    groq_tpm_limit: int = 6000
    nvidia_rpm_limit: int = 30
    run_ttl_hours: int = 24
    max_interviews: int = 25
    max_audio_minutes_per_run: int = 60

    allowed_origins: tuple[str, ...] = ("http://localhost:3000",)
    database_url: str = "./verisynth.db"

    def provider_health_flags(self) -> dict[str, bool]:
        """Return non-secret boolean availability flags for /api/health."""
        return {
            "gemini": bool(self.gemini_api_key),
            "groq": bool(self.groq_api_key),
            "nvidia": bool(self.nvidia_api_key),
            "openrouter": bool(self.openrouter_api_key),
            "ollama": bool(self.ollama_base_url),
        }

    def has_any_llm_provider(self) -> bool:
        """Return True iff at least one LLM provider credential or endpoint is configured."""
        return any(self.provider_health_flags().values())


def _parse_int(raw: str | None, default: int, name: str) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        val = int(raw.strip())
    except ValueError as exc:
        raise ConfigError("VALIDATION_ERROR", f"{name} must be an integer.") from exc
    if val <= 0:
        raise ConfigError("VALIDATION_ERROR", f"{name} must be positive.")
    return val


def read_dotenv_values(dotenv_path: Path) -> dict[str, str]:
    """Parse a local .env file without mutating os.environ or logging values."""
    if not dotenv_path.is_file():
        return {}
    parsed: dict[str, str] = {}
    for line in dotenv_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            parsed[key] = value
    return parsed


def load_settings(
    env: Mapping[str, str] | None = None,
    *,
    dotenv_path: Path | None = None,
    require_provider: bool = True,
) -> Settings:
    """Load Settings from env (optionally falling back to dotenv_path) and validate."""
    merged: dict[str, str] = {}
    if dotenv_path is not None:
        merged.update(read_dotenv_values(dotenv_path))
    source = os.environ if env is None else env
    for k, v in source.items():
        merged[k] = v

    origins_raw = merged.get("ALLOWED_ORIGINS", "http://localhost:3000")
    origins = tuple(
        cleaned for o in origins_raw.split(",") if (cleaned := o.strip().rstrip("/"))
    ) or ("http://localhost:3000",)

    settings = Settings(
        gemini_api_key=merged.get("GEMINI_API_KEY", "").strip(),
        groq_api_key=merged.get("GROQ_API_KEY", "").strip(),
        nvidia_api_key=merged.get("NVIDIA_API_KEY", "").strip(),
        openrouter_api_key=merged.get("OPENROUTER_API_KEY", "").strip(),
        ollama_base_url=merged.get("OLLAMA_BASE_URL", "").strip().rstrip("/"),
        nvidia_base_url=(
            merged.get("NVIDIA_BASE_URL", "").strip().rstrip("/") or DEFAULT_NVIDIA_BASE_URL
        ),
        model_extract_primary=merged.get("MODEL_EXTRACT_PRIMARY", "").strip(),
        model_cluster_primary=merged.get("MODEL_CLUSTER_PRIMARY", "").strip(),
        model_extract_fallback_groq=merged.get("MODEL_EXTRACT_FALLBACK_GROQ", "").strip(),
        model_nvidia=merged.get("MODEL_NVIDIA", "").strip(),
        model_fallback_openrouter=merged.get("MODEL_FALLBACK_OPENROUTER", "").strip(),
        model_fallback_ollama=merged.get("MODEL_FALLBACK_OLLAMA", "").strip(),
        model_transcribe_groq=merged.get("MODEL_TRANSCRIBE_GROQ", "").strip(),
        groq_tpm_limit=_parse_int(merged.get("GROQ_TPM_LIMIT"), 6000, "GROQ_TPM_LIMIT"),
        nvidia_rpm_limit=_parse_int(merged.get("NVIDIA_RPM_LIMIT"), 30, "NVIDIA_RPM_LIMIT"),
        run_ttl_hours=_parse_int(merged.get("RUN_TTL_HOURS"), 24, "RUN_TTL_HOURS"),
        max_interviews=_parse_int(merged.get("MAX_INTERVIEWS"), 25, "MAX_INTERVIEWS"),
        max_audio_minutes_per_run=_parse_int(
            merged.get("MAX_AUDIO_MINUTES_PER_RUN"), 60, "MAX_AUDIO_MINUTES_PER_RUN"
        ),
        allowed_origins=origins,
        database_url=merged.get("DATABASE_URL", "").strip() or "./verisynth.db",
    )
    if require_provider and not settings.has_any_llm_provider():
        raise ConfigError(
            "PROVIDER_UNAVAILABLE",
            "At least one LLM provider key or OLLAMA_BASE_URL must be configured at startup.",
        )
    return settings
