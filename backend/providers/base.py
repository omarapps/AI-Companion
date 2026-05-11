from __future__ import annotations

from abc import ABC, abstractmethod
from typing import AsyncGenerator

from backend.models.llm import ModelInfo, ProviderStatus


class BaseLLMProvider(ABC):
    @abstractmethod
    async def complete(self, messages: list[dict], model: str, **kwargs) -> dict:
        ...

    @abstractmethod
    async def stream(self, messages: list[dict], model: str, **kwargs) -> AsyncGenerator[str, None]:
        ...

    @abstractmethod
    async def health_check(self) -> ProviderStatus:
        ...

    @abstractmethod
    def list_models(self) -> list[ModelInfo]:
        ...
