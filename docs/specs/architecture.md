# System Architecture Specification

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. Architecture Overview

Layered monolith with clear separation, designed to evolve into a modular plugin system.

```
┌────────────────────────────────────────────────────┐
│               PRESENTATION LAYER                    │
│    React Frontend (SPA) — localhost:5173            │
│    [Chat] [Settings] [Navbar] [ModelPicker]         │
├────────────────────── HTTP/SSE ────────────────────┤
│               API GATEWAY LAYER                     │
│    FastAPI — localhost:8000                          │
│    [CORS] [Logging] [ErrorHandler] Middleware        │
│    [/chat] [/health] [/models] Routers              │
├────────────────────────────────────────────────────┤
│               SERVICE LAYER                         │
│    [ChatService] [LLMRouter] [ConfigService]        │
├────────────────────────────────────────────────────┤
│               PROVIDER LAYER                        │
│    LiteLLM → [OpenAI] [Anthropic] [Gemini] [Ollama]│
└────────────────────────────────────────────────────┘
```

---

## 2. Backend Component Structure

```
backend/
├── main.py                     # Entry point & lifespan
├── config.py                   # Pydantic Settings
├── exceptions.py               # Custom exception hierarchy
├── api/
│   ├── deps.py                 # Dependency injection
│   └── routes/
│       ├── chat.py             # POST /api/chat (streaming SSE)
│       ├── health.py           # GET /api/health
│       └── models.py           # GET /api/models
├── core/
│   ├── chat_service.py         # Chat orchestration
│   ├── llm_router.py           # Multi-provider routing
│   ├── prompt_builder.py       # System prompt construction
│   └── stream_handler.py       # SSE stream management
├── providers/
│   ├── base.py                 # Abstract provider interface
│   ├── openai_provider.py
│   ├── anthropic_provider.py
│   └── ollama_provider.py
├── models/
│   ├── chat.py                 # ChatMessage, ChatRequest, ChatResponse
│   ├── llm.py                  # ModelInfo, ProviderConfig
│   └── common.py               # ErrorResponse, etc.
├── middleware/
│   ├── cors.py
│   ├── logging_middleware.py
│   └── error_handler.py
└── utils/
    ├── logger.py               # Structured logging
    └── security.py             # API key management
```

## 3. Frontend Component Structure

```
frontend/src/
├── main.tsx
├── App.tsx
├── api/
│   ├── client.ts               # Axios instance
│   ├── chat.ts                 # Chat API functions
│   └── models.ts               # Models API functions
├── components/
│   ├── chat/
│   │   ├── ChatContainer.tsx
│   │   ├── MessageList.tsx
│   │   ├── MessageBubble.tsx
│   │   ├── ChatInput.tsx
│   │   └── TypingIndicator.tsx
│   ├── layout/
│   │   ├── Sidebar.tsx
│   │   ├── Header.tsx
│   │   └── MainLayout.tsx
│   └── common/
│       ├── Button.tsx
│       ├── Dropdown.tsx
│       └── ErrorBoundary.tsx
├── hooks/
│   ├── useChat.ts
│   ├── useModels.ts
│   └── useTheme.ts
├── types/
│   ├── chat.ts
│   ├── models.ts
│   └── api.ts
├── styles/
│   ├── globals.css
│   ├── chat.css
│   └── layout.css
└── utils/
    ├── constants.ts
    └── formatters.ts
```

---

## 4. Data Flow — Chat Message (Streaming)

```
User types message → Frontend adds to UI → Shows typing indicator
→ POST /api/chat (SSE) → Backend validates → Builds system prompt
→ LLM Router selects provider → Streams to LLM API
→ Token chunks flow back: LLM → Router → Backend → SSE → Frontend
→ Frontend appends each token → On [DONE]: finalize message
```

## 5. LLM Provider Selection Flow

```
Request arrives → User specified model? 
  → Yes: use it | No: use default
→ Provider available? 
  → Yes: send request | No: try fallback
→ Response OK? 
  → Yes: stream back | Rate Limited: retry with backoff | Error: fallback
→ All fallbacks exhausted: return error
```

---

## 6. Error Handling Hierarchy

```
AppException
├── LLMException
│   ├── ProviderUnavailableError
│   ├── RateLimitError
│   ├── InvalidAPIKeyError
│   └── ModelNotFoundError
├── ValidationError
├── ConfigurationError
└── InternalError
```

## 7. Logging Strategy

| Level | What to Log |
|---|---|
| DEBUG | Prompt construction, internal state |
| INFO | Request received, model selected, response complete |
| WARNING | Fallback triggered, rate limit approached |
| ERROR | Provider failure, unhandled exception |
| CRITICAL | Startup failure, all providers down |

## 8. Configuration Priority

```
1. Environment variables (highest)
2. .env file
3. config.yaml (optional)
4. Code defaults (lowest)
```

## 9. Extension Points for Future Phases

| Extension Point | Mechanism | Future Phase |
|---|---|---|
| Message Pre-processor | Middleware chain | Phase 5 (Content filtering) |
| Message Post-processor | Event hook | Phase 2 (Fact extraction) |
| Storage Backend | Repository interface | Phase 2 (SQLite, ChromaDB) |
| Provider Adapter | Abstract base class | Phase 6 (New providers) |
| Auth Middleware | Middleware slot | Phase 5 (Authentication) |
| Notification Channel | Event bus | Phase 4 (Toast notifications) |
