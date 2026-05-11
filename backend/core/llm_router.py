from __future__ import annotations

import asyncio
from typing import AsyncGenerator

from backend.config import AppConfig
from backend.exceptions import AllProvidersDownError, ModelNotFoundError, ProviderUnavailableError
from backend.models.llm import ModelInfo, ProviderStatus
from backend.providers.base import BaseLLMProvider
from backend.providers.openai_provider import OpenAIProvider
from backend.providers.anthropic_provider import AnthropicProvider
from backend.providers.ollama_provider import OllamaProvider
from backend.providers.google_provider import GoogleProvider
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class LLMRouter:
    def __init__(self, config: AppConfig):
        self.config = config
        self.providers: dict[str, BaseLLMProvider] = {}
        self.fallback_chain: list[str] = []
        self._init_providers(config)

    def _init_providers(self, config: AppConfig) -> None:
        if config.OPENAI_API_KEY:
            self.providers["openai"] = OpenAIProvider(api_key=config.OPENAI_API_KEY)

        if config.ANTHROPIC_API_KEY:
            self.providers["anthropic"] = AnthropicProvider(api_key=config.ANTHROPIC_API_KEY)

        if config.GOOGLE_API_KEY:
            self.providers["google"] = GoogleProvider(api_key=config.GOOGLE_API_KEY)

        self.providers["ollama"] = OllamaProvider(base_url=config.OLLAMA_BASE_URL)

        fallback_str = config.FALLBACK_CHAIN or config.DEFAULT_MODEL
        self.fallback_chain = [m.strip() for m in fallback_str.split(",")]

    def _get_model_provider(self, model: str) -> str | None:
        for provider_name, provider in self.providers.items():
            for m in provider.list_models():
                if m.id == model:
                    return provider_name
        return None

    async def route(
        self, messages: list[dict], model: str | None = None, **kwargs
    ) -> AsyncGenerator[str, None]:
        model = model or self.config.DEFAULT_MODEL

        chain = [model] + [m for m in self.fallback_chain if m != model]

        last_error: Exception | None = None

        for candidate_model in chain:
            provider_name = self._get_model_provider(candidate_model)
            if not provider_name:
                logger.warning("model_not_found_in_chain", model=candidate_model)
                continue

            provider = self.providers.get(provider_name)
            if not provider:
                continue

            try:
                logger.info("routing", model=candidate_model, provider=provider_name)
                async for token in provider.stream(messages, candidate_model, **kwargs):
                    yield token
                return
            except Exception as e:
                last_error = e
                logger.warning(
                    "fallback_triggered",
                    model=candidate_model,
                    provider=provider_name,
                    error=str(e),
                )
                continue

        raise AllProvidersDownError(
            message="All LLM providers failed to respond.",
            details={"last_error": str(last_error)} if last_error else None,
        )

    async def health_check(self) -> dict:
        results: dict[str, ProviderStatus] = {}
        for name, provider in self.providers.items():
            try:
                results[name] = await provider.health_check()
            except Exception as e:
                results[name] = ProviderStatus(status="unavailable", error=str(e))
        return results
