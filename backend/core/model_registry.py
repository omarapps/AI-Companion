from __future__ import annotations

from backend.models.llm import CostTier, ModelInfo, SpeedTier


class ModelRegistry:
    def __init__(self) -> None:
        self._models: dict[str, ModelInfo] = {}
        self._provider_index: dict[str, list[str]] = {}
        self._default_model: str = "gpt-4o"
        self._init_catalog()

    def _add(self, info: ModelInfo) -> None:
        self._models[info.id] = info
        self._provider_index.setdefault(info.provider, []).append(info.id)

    def get_all(self) -> list[ModelInfo]:
        return list(self._models.values())

    def get_by_provider(self, provider: str) -> list[ModelInfo]:
        ids = self._provider_index.get(provider, [])
        return [self._models[i] for i in ids]

    def get_by_capability(self, capability: str) -> list[ModelInfo]:
        return [m for m in self._models.values() if capability in m.strengths]

    def get_best_for_capability(
        self, capability: str, preferred_provider: str | None = None
    ) -> ModelInfo | None:
        candidates = self.get_by_capability(capability)
        if not candidates:
            return None
        if preferred_provider:
            for m in candidates:
                if m.provider == preferred_provider:
                    return m
        return candidates[0]

    def find(self, model_id: str) -> ModelInfo | None:
        return self._models.get(model_id)

    def get_default(self) -> ModelInfo:
        return self._models[self._default_model]

    def is_supported(self, model_id: str) -> bool:
        return model_id in self._models

    def get_default_id(self) -> str:
        return self._default_model

    def _init_catalog(self) -> None:
        # ── OpenAI ──────────────────────────────────────────────
        self._add(ModelInfo(
            id="gpt-4o", name="GPT-4o", provider="openai",
            capabilities=["text", "vision"], max_tokens=128000, is_default=True,
            context_window=128000, cost_tier=CostTier.medium, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True, supports_vision=True,
            strengths=["reasoning", "vision", "tools", "multilingual", "code"],
        ))
        self._add(ModelInfo(
            id="gpt-4o-mini", name="GPT-4o Mini", provider="openai",
            capabilities=["text", "vision"], max_tokens=128000,
            context_window=128000, cost_tier=CostTier.low, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True, supports_vision=True,
            strengths=["fast", "multilingual", "instruction"],
        ))
        self._add(ModelInfo(
            id="gpt-4.1", name="GPT-4.1", provider="openai",
            capabilities=["text"], max_tokens=128000,
            context_window=128000, cost_tier=CostTier.medium, speed_tier=SpeedTier.medium,
            supports_streaming=True, supports_tools=True,
            strengths=["reasoning", "code", "instruction"],
        ))
        self._add(ModelInfo(
            id="gpt-4.1-mini", name="GPT-4.1 Mini", provider="openai",
            capabilities=["text"], max_tokens=128000,
            context_window=128000, cost_tier=CostTier.low, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True,
            strengths=["fast", "code", "instruction"],
        ))
        self._add(ModelInfo(
            id="gpt-4.1-nano", name="GPT-4.1 Nano", provider="openai",
            capabilities=["text"], max_tokens=128000,
            context_window=128000, cost_tier=CostTier.low, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True,
            strengths=["fast", "instruction"],
        ))
        self._add(ModelInfo(
            id="o3-mini", name="o3 Mini", provider="openai",
            capabilities=["text"], max_tokens=200000,
            context_window=200000, cost_tier=CostTier.medium, speed_tier=SpeedTier.slow,
            supports_streaming=True, supports_tools=True,
            strengths=["reasoning", "code"],
        ))
        self._add(ModelInfo(
            id="o4-mini", name="o4 Mini", provider="openai",
            capabilities=["text"], max_tokens=200000,
            context_window=200000, cost_tier=CostTier.medium, speed_tier=SpeedTier.medium,
            supports_streaming=True, supports_tools=True,
            strengths=["reasoning", "code"],
        ))
        self._add(ModelInfo(
            id="dall-e-3", name="DALL-E 3", provider="openai",
            capabilities=["image"], max_tokens=4096,
            context_window=4096, cost_tier=CostTier.high, speed_tier=SpeedTier.medium,
            supports_streaming=False, supports_image_generation=True,
            strengths=["image-generation"],
        ))

        # ── Anthropic ──────────────────────────────────────────────
        self._add(ModelInfo(
            id="claude-sonnet-4-20250514", name="Claude Sonnet 4", provider="anthropic",
            capabilities=["text"], max_tokens=200000,
            context_window=200000, cost_tier=CostTier.medium, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True,
            strengths=["reasoning", "code", "creative", "tools"],
        ))
        self._add(ModelInfo(
            id="claude-4-20250514", name="Claude 4", provider="anthropic",
            capabilities=["text"], max_tokens=200000,
            context_window=200000, cost_tier=CostTier.high, speed_tier=SpeedTier.medium,
            supports_streaming=True, supports_tools=True,
            strengths=["reasoning", "code", "creative", "tools"],
        ))
        self._add(ModelInfo(
            id="claude-3-5-haiku", name="Claude 3.5 Haiku", provider="anthropic",
            capabilities=["text"], max_tokens=200000,
            context_window=200000, cost_tier=CostTier.low, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True,
            strengths=["fast", "instruction", "code"],
        ))

        # ── Google Gemini ──────────────────────────────────────────
        self._add(ModelInfo(
            id="gemini-2.0-flash", name="Gemini 2.0 Flash", provider="google",
            capabilities=["text", "vision"], max_tokens=1048576,
            context_window=1048576, cost_tier=CostTier.low, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True, supports_vision=True,
            strengths=["fast", "vision", "multilingual", "code"],
        ))
        self._add(ModelInfo(
            id="gemini-2.0-pro", name="Gemini 2.0 Pro", provider="google",
            capabilities=["text", "vision"], max_tokens=1048576,
            context_window=1048576, cost_tier=CostTier.medium, speed_tier=SpeedTier.medium,
            supports_streaming=True, supports_tools=True, supports_vision=True,
            strengths=["reasoning", "code", "vision", "long-context"],
        ))
        self._add(ModelInfo(
            id="gemini-2.0-flash-lite", name="Gemini 2.0 Flash Lite", provider="google",
            capabilities=["text", "vision"], max_tokens=1048576,
            context_window=1048576, cost_tier=CostTier.free, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=False, supports_vision=True,
            strengths=["fast", "instruction"],
        ))
        self._add(ModelInfo(
            id="gemini-1.5-pro", name="Gemini 1.5 Pro", provider="google",
            capabilities=["text", "vision"], max_tokens=1048576,
            context_window=1048576, cost_tier=CostTier.medium, speed_tier=SpeedTier.medium,
            supports_streaming=True, supports_tools=True, supports_vision=True,
            strengths=["reasoning", "code", "long-context"],
        ))
        self._add(ModelInfo(
            id="gemini-1.5-flash", name="Gemini 1.5 Flash", provider="google",
            capabilities=["text", "vision"], max_tokens=1048576,
            context_window=1048576, cost_tier=CostTier.low, speed_tier=SpeedTier.fast,
            supports_streaming=True, supports_tools=True, supports_vision=True,
            strengths=["fast", "multilingual", "instruction"],
        ))
        self._add(ModelInfo(
            id="gemini-2.0-flash-thinking-exp", name="Gemini 2.0 Flash Thinking", provider="google",
            capabilities=["text", "vision"], max_tokens=1048576,
            context_window=1048576, cost_tier=CostTier.free, speed_tier=SpeedTier.slow,
            supports_streaming=True, supports_tools=False, supports_vision=True,
            strengths=["reasoning", "creative"],
        ))
        self._add(ModelInfo(
            id="gemini-2.5-pro", name="Gemini 2.5 Pro", provider="google",
            capabilities=["text", "vision"], max_tokens=1048576,
            context_window=1048576, cost_tier=CostTier.high, speed_tier=SpeedTier.medium,
            supports_streaming=True, supports_tools=True, supports_vision=True,
            strengths=["reasoning", "code", "vision", "long-context"],
        ))

        # ── Ollama ──────────────────────────────────────────────
        self._add(ModelInfo(
            id="llama3", name="Llama 3", provider="ollama",
            capabilities=["text"], max_tokens=8192,
            context_window=8192, cost_tier=CostTier.free, speed_tier=SpeedTier.fast,
            supports_streaming=True,
            strengths=["instruction", "fast"],
        ))
        self._add(ModelInfo(
            id="mistral", name="Mistral", provider="ollama",
            capabilities=["text"], max_tokens=8192,
            context_window=8192, cost_tier=CostTier.free, speed_tier=SpeedTier.fast,
            supports_streaming=True,
            strengths=["instruction", "fast", "multilingual"],
        ))
        self._add(ModelInfo(
            id="codellama", name="Code Llama", provider="ollama",
            capabilities=["text"], max_tokens=16384,
            context_window=16384, cost_tier=CostTier.free, speed_tier=SpeedTier.medium,
            supports_streaming=True,
            strengths=["code"],
        ))
        self._add(ModelInfo(
            id="deepseek-coder", name="DeepSeek Coder", provider="ollama",
            capabilities=["text"], max_tokens=16384,
            context_window=16384, cost_tier=CostTier.free, speed_tier=SpeedTier.medium,
            supports_streaming=True,
            strengths=["code", "reasoning"],
        ))


_registry: ModelRegistry | None = None


def get_model_registry() -> ModelRegistry:
    global _registry
    if _registry is None:
        _registry = ModelRegistry()
    return _registry
