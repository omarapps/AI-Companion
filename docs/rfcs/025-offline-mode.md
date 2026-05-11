# RFC-025: Offline Mode & Ollama Strategy

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 6

---

## Summary

This RFC defines how the companion operates when the internet is unavailable — automatically switching to local LLMs via Ollama, maintaining full functionality, and syncing any offline-generated data when connectivity returns.

---

## Motivation

A true **personal companion** must be available anytime — even on an airplane, in a rural area, or during an ISP outage. The system should:
1. Detect connectivity loss automatically
2. Switch to local models transparently
3. Continue all core functions (chat, memory, tasks)
4. Sync gracefully when back online

---

## Design

### Why Ollama (Not Other Local Inference)

| Alternative | Why Rejected |
|---|---|
| llama.cpp directly | Low-level C++, harder to manage models |
| vLLM | Server-oriented, GPU required, complex setup |
| LocalAI | Less mature, smaller community |
| HuggingFace Transformers | Heavy dependencies, slow without GPU |
| **Ollama** ✅ | Simple CLI/API, model management, cross-platform, active development |

### Connectivity Detection

```
Every 30 seconds (or on request failure):
    │
    ├──► HEAD request to api.openai.com (timeout: 5s)
    │
    ├──► Online:
    │    ├── Use configured remote providers
    │    └── If was offline → trigger sync
    │
    └──► Offline:
         ├── Check Ollama availability (localhost:11434)
         ├── Available → switch to local models
         └── Unavailable → graceful error
              "No AI models available. Please start Ollama or restore internet."
```

### Model Recommendations

| Use Case | Recommended Model | Size | Quality |
|---|---|---|---|
| General chat | llama3:8b-instruct-q4_K_M | ~4.7 GB | Good |
| Fast responses | mistral:7b-instruct-q4_K_M | ~4.1 GB | Good |
| Arabic support | qwen2:7b-instruct-q4_K_M | ~4.4 GB | Good Arabic |
| Code generation | codellama:7b-instruct-q4_K_M | ~3.8 GB | Good for code |
| Embeddings | nomic-embed-text | ~274 MB | Fast, decent |

### Degraded Functionality Matrix

| Feature | Online | Offline (Ollama) | Offline (No Ollama) |
|---|---|---|---|
| Chat conversation | ✅ Full quality | ✅ Reduced quality | ❌ Unavailable |
| Memory retrieval | ✅ | ✅ (local) | ✅ (local, no LLM) |
| Fact extraction | ✅ | ⚠️ Lower accuracy | ❌ Skipped |
| Email check | ✅ | ❌ No internet | ❌ No internet |
| Calendar sync | ✅ | ❌ No internet | ❌ No internet |
| File processing | ✅ | ✅ Local parsing | ✅ Local parsing |
| RAG queries | ✅ | ✅ Local embeddings | ⚠️ Search only |
| Notifications | ✅ All channels | ✅ Toast + in-app | ✅ Toast + in-app |
| Skills (web-dependent) | ✅ | ❌ No internet | ❌ No internet |
| Skills (local) | ✅ | ✅ | ✅ |

### Sync-on-Reconnect Strategy

```
Internet restored (detected by connectivity monitor)
    │
    ├──► Phase 1: Outbound sync
    │    ├── Upload any queued notifications
    │    ├── Sync memory changes to ChromaDB
    │    └── Queue email/calendar checks
    │
    ├──► Phase 2: Quality upgrade
    │    ├── Re-validate facts extracted by local model
    │    │    (local models have lower accuracy)
    │    ├── Update confidence scores
    │    └── Remove low-confidence extractions
    │
    └──► Phase 3: Catch-up
         ├── Run email check immediately
         ├── Run calendar sync
         └── Process any missed scheduled jobs
```

### LLM Router Modifications

```python
# Enhanced router with offline support
class LLMRouter:
    async def complete(self, messages, model=None, **kwargs):
        if model and self._is_ollama_model(model):
            return await self.ollama.complete(messages, model)
        
        if await self.connectivity.check():
            # Online: use remote providers with fallback
            try:
                return await self._remote_complete(messages, model, **kwargs)
            except ProviderError:
                # Remote failed — try Ollama fallback
                if await self.ollama.is_available():
                    return await self.ollama.complete(messages, self._map_model(model))
                raise
        else:
            # Offline: use Ollama
            if not await self.ollama.is_available():
                raise NoModelAvailableError(
                    "No internet and Ollama is not running. "
                    "Please start Ollama or restore internet connection."
                )
            return await self.ollama.complete(
                messages, 
                model=config.OLLAMA_DEFAULT_MODEL
            )
    
    def _map_model(self, remote_model: str) -> str:
        """Map remote model names to local equivalents."""
        mapping = {
            "gpt-4o": "llama3:8b",
            "gpt-4o-mini": "mistral:7b",
            "claude-3-opus": "llama3:8b",
            "claude-3-haiku": "mistral:7b",
        }
        return mapping.get(remote_model, config.OLLAMA_DEFAULT_MODEL)
```

---

## Decision

Use **Ollama** as the local LLM backend for offline operation. Connectivity is monitored every 30 seconds with automatic switching. Recommend **llama3:8b** for general use and **qwen2:7b** for Arabic. On reconnect, re-validate offline extractions with stronger remote models. The LLM Router transparently handles online/offline switching with model mapping. Features requiring internet (email, calendar) are gracefully disabled offline.
