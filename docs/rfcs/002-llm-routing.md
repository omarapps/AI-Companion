# RFC-002: LLM Routing & Provider Abstraction

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 1 (foundation), Phase 6 (full dynamic routing)

---

## Summary

This RFC defines how the system selects, calls, and manages multiple LLM providers. The routing layer is the brain of the system — it decides which model handles each request based on capability, availability, cost, and user preference.

---

## Motivation

The system must work with multiple LLM providers simultaneously:
- **OpenAI** (GPT-4o) — Primary for general chat
- **Anthropic** (Claude) — Alternative for complex reasoning
- **Google** (Gemini) — Vision capabilities
- **Ollama** (Local) — Privacy-sensitive tasks, offline mode

We need a unified interface that:
1. Abstracts away provider differences
2. Handles failures with automatic fallback
3. Supports user model preference
4. Is extensible for future providers and smart routing

---

## Design

### Architecture

```
┌──────────────────────────────────────────────┐
│                 LLM Router                    │
│                                              │
│  ┌──────────────┐    ┌───────────────────┐   │
│  │ Model        │    │ Fallback          │   │
│  │ Selector     │───►│ Chain             │   │
│  └──────────────┘    └───────────────────┘   │
│         │                     │               │
│  ┌──────▼──────────────────────▼───────────┐  │
│  │           LiteLLM Unified Layer         │  │
│  └──────┬──────────┬──────────┬───────────┘  │
│         │          │          │              │
│  ┌──────▼──┐ ┌─────▼────┐ ┌──▼──────────┐   │
│  │ OpenAI  │ │Anthropic │ │ Ollama      │   │
│  │ Adapter │ │ Adapter  │ │ Adapter     │   │
│  └─────────┘ └──────────┘ └─────────────┘   │
└──────────────────────────────────────────────┘
```

### Provider Interface

```python
from abc import ABC, abstractmethod
from typing import AsyncGenerator

class BaseLLMProvider(ABC):
    """Abstract base for all LLM providers."""
    
    @abstractmethod
    async def complete(
        self, messages: list[dict], model: str, **kwargs
    ) -> dict:
        """Non-streaming completion."""
        ...
    
    @abstractmethod
    async def stream(
        self, messages: list[dict], model: str, **kwargs
    ) -> AsyncGenerator[str, None]:
        """Streaming completion yielding token chunks."""
        ...
    
    @abstractmethod
    async def health_check(self) -> ProviderStatus:
        """Check if provider is reachable."""
        ...
    
    @abstractmethod
    def list_models(self) -> list[ModelInfo]:
        """Return available models for this provider."""
        ...
```

### LLM Router Logic

```python
class LLMRouter:
    def __init__(self, config: AppConfig):
        self.providers: dict[str, BaseLLMProvider] = {}
        self.fallback_chain: list[str] = []
        self.model_to_provider: dict[str, str] = {}
    
    async def route(
        self, 
        messages: list[dict],
        model: str | None = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Route a request to the appropriate provider.
        
        Selection order:
        1. Explicit model from user → find its provider
        2. Default model from config → use default provider
        3. If provider fails → walk the fallback chain
        """
        ...
```

### Fallback Strategy

```
Request → Provider A (primary)
          ├─ Success → return response
          └─ Failure → Provider B (fallback 1)
                       ├─ Success → return response  
                       └─ Failure → Provider C (fallback 2)
                                    ├─ Success → return response
                                    └─ Failure → ERROR: All providers down
```

**Retry policy per provider:**
- Max 2 retries with exponential backoff
- Initial delay: 1 second, max delay: 10 seconds
- Rate limit (429): Wait the `Retry-After` header duration
- Timeout (504): No retry, move to fallback immediately

### Model-to-Provider Mapping

```python
MODEL_REGISTRY = {
    # OpenAI
    "gpt-4o": {"provider": "openai", "capabilities": ["text", "vision"]},
    "gpt-4o-mini": {"provider": "openai", "capabilities": ["text", "vision"]},
    
    # Anthropic
    "claude-sonnet-4-20250514": {"provider": "anthropic", "capabilities": ["text"]},
    "claude-haiku-4-20250514": {"provider": "anthropic", "capabilities": ["text"]},
    
    # Ollama (local)
    "llama3": {"provider": "ollama", "capabilities": ["text"]},
    "mistral": {"provider": "ollama", "capabilities": ["text"]},
}
```

---

## Configuration

```bash
# .env
DEFAULT_MODEL=gpt-4o
FALLBACK_CHAIN=gpt-4o,claude-sonnet-4-20250514,llama3

OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
OLLAMA_BASE_URL=http://localhost:11434
```

---

## Phase 1 Scope vs Future

| Feature | Phase 1 | Future Phase |
|---|---|---|
| Manual model selection | ✅ | — |
| Fallback on failure | ✅ | — |
| LiteLLM as abstraction | ✅ | — |
| Cost-aware routing | ❌ | Phase 4 |
| Capability-based auto-routing | ❌ | Phase 3 (vision) |
| Privacy-based routing | ❌ | Phase 5 |
| Load balancing | ❌ | Phase 6 |

---

## Decision

Use **LiteLLM** as the unified abstraction layer with a custom `LLMRouter` class on top that manages selection and fallback logic. This gives us the simplicity of a library for provider differences while retaining full control over routing decisions.
