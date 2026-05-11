from __future__ import annotations

from typing import AsyncGenerator

from litellm import acompletion

from backend.providers.base import BaseLLMProvider
from backend.models.llm import ModelInfo, ProviderStatus
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class OllamaProvider(BaseLLMProvider):
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url

    async def complete(self, messages: list[dict], model: str, **kwargs) -> dict:
        response = await acompletion(
            model=f"ollama/{model}",
            messages=messages,
            api_base=self.base_url,
            **kwargs,
        )
        return {
            "content": response.choices[0].message.content,
            "model": response.model,
            "usage": dict(response.usage) if response.usage else {},
        }

    async def stream(self, messages: list[dict], model: str, **kwargs) -> AsyncGenerator[str, None]:
        response = await acompletion(
            model=f"ollama/{model}",
            messages=messages,
            api_base=self.base_url,
            stream=True,
            **kwargs,
        )
        async for chunk in response:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta and delta.content:
                yield delta.content

    async def health_check(self) -> ProviderStatus:
        return ProviderStatus(status="available")

    def list_models(self) -> list[ModelInfo]:
        from backend.core.model_registry import get_model_registry
        return get_model_registry().get_by_provider("ollama")
