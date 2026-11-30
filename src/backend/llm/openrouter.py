"""OpenRouter :free fallback OpenAI-compatible provider adapter."""

from __future__ import annotations

import httpx
from src.backend.llm.base import OpenAICompatibleProvider

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterProvider(OpenAICompatibleProvider):
    """OpenRouter :free fallback adapter."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str = OPENROUTER_BASE_URL,
        client: httpx.Client | None = None,
    ) -> None:
        super().__init__(
            name="openrouter",
            api_key=api_key,
            base_url=base_url,
            model=model,
            client=client,
        )
