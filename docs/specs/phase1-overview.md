# Phase 1 — Foundation & Infrastructure: Overview Specification

> **Document Version:** 1.0  
> **Status:** Draft  
> **Created:** 2026-05-08  
> **Last Updated:** 2026-05-08  

---

## 1. Executive Summary

Phase 1 establishes the foundational architecture of the **Personal AI Companion** — a locally-running, persistent digital companion. This phase delivers a minimal but fully functional system: a FastAPI backend, a React frontend, and an LLM routing layer capable of communicating with multiple AI providers.

### Scope Boundaries

| In Scope | Out of Scope |
|---|---|
| Project structure & scaffolding | Long-term memory (Phase 2) |
| FastAPI backend with core endpoints | Voice input/output (Phase 3) |
| LLM Router with multi-provider support | Automation & scheduling (Phase 4) |
| React + Vite frontend chat UI | Governance & parental controls (Phase 5) |
| Configuration & secrets management | Skills system (Phase 6) |
| Docker containerization | Mobile app / PWA |
| Basic logging & error handling | Advanced RAG |
| Streaming responses (SSE) | Multi-user authentication |

### Success Criteria

1. **Functional Chat:** User can send a text message via browser and receive a streaming response from an LLM.
2. **Multi-Provider:** System supports at least 2 LLM providers (OpenAI + Anthropic) with automatic fallback.
3. **Local First:** Entire system runs locally on the user's machine.
4. **Cross-Platform Ready:** Architecture is designed to work on Windows, Linux, and macOS.
5. **Developer Experience:** A single command (`docker-compose up`) starts the entire system.

---

## 2. System Context

```
┌─────────────────────────────────────────────────────────┐
│                   User's Local Machine                  │
│                                                         │
│  ┌──────────────┐    HTTP/SSE    ┌──────────────────┐   │
│  │   Frontend   │◄─────────────►│     Backend      │   │
│  │  (React)     │  localhost:5173│   (FastAPI)      │   │
│  │              │               │  localhost:8000   │   │
│  └──────────────┘               │                  │   │
│                                 │  ┌────────────┐  │   │
│                                 │  │ LLM Router │  │   │
│                                 │  └─────┬──────┘  │   │
│                                 └────────┼─────────┘   │
│                                          │              │
└──────────────────────────────────────────┼──────────────┘
                                           │ HTTPS
                              ┌────────────┼────────────┐
                              │    External LLM APIs    │
                              │  ┌───────┐ ┌─────────┐  │
                              │  │OpenAI │ │Anthropic│  │
                              │  └───────┘ └─────────┘  │
                              │  ┌───────┐ ┌─────────┐  │
                              │  │Gemini │ │ Ollama  │  │
                              │  └───────┘ └─────────┘  │
                              └─────────────────────────┘
```

---

## 3. Non-Functional Requirements

### 3.1 Performance
| Metric | Target |
|---|---|
| Time to first token (streaming) | < 2 seconds (network dependent) |
| Backend cold start | < 3 seconds |
| Frontend initial load | < 1.5 seconds |
| Memory footprint (backend) | < 300 MB |
| Memory footprint (frontend) | < 100 MB |

### 3.2 Reliability
- Backend auto-restarts on crash (via Docker restart policy).
- LLM fallback if primary provider is unavailable.
- Graceful error messages displayed to the user.
- Request timeout: 120 seconds for LLM calls.

### 3.3 Security
- API keys stored in `.env` file, never committed to git.
- `.env` added to `.gitignore` by default.
- CORS restricted to `localhost` origins only.
- No external network access except to configured LLM APIs.
- Input sanitization on all user-provided data.

### 3.4 Compatibility
- **Python:** 3.11+
- **Node.js:** 20 LTS+
- **OS:** Windows 10+, Ubuntu 22.04+, macOS 13+
- **Browsers:** Chrome 120+, Firefox 120+, Edge 120+
- **Docker:** 24.0+ with Compose v2

### 3.5 Developer Experience
- Hot-reload for both frontend and backend during development.
- Comprehensive `.env.example` with documentation.
- Clear error messages with resolution hints.
- Structured logging with configurable levels.

---

## 4. Technology Decisions

| Component | Technology | Rationale |
|---|---|---|
| Backend Framework | FastAPI | Async-native, auto OpenAPI docs, excellent Python ecosystem |
| ASGI Server | Uvicorn | Production-grade, fast, supports hot-reload |
| LLM Abstraction | LiteLLM | Unified interface for 100+ LLM providers |
| Frontend Framework | React 18+ | Rich ecosystem, TypeScript support, large community |
| Build Tool | Vite | Fast HMR, native ESM, minimal config |
| Language (FE) | TypeScript | Type safety, better DX, catch errors early |
| HTTP Client (FE) | Axios | Interceptors, SSE support, error handling |
| Markdown Rendering | react-markdown | Mature, extensible, supports GFM |
| Containerization | Docker Compose | Multi-service orchestration, reproducible environments |
| Secrets Management | python-dotenv + keyring | Simple for dev, secure for production |
| Logging | Python `logging` + `structlog` | Structured JSON logs, correlation IDs |

---

## 5. Deliverables Checklist

### Sprint 1 (Days 1-5): Environment & Backend Core
- [ ] Project directory structure created
- [ ] Python virtual environment with all dependencies
- [ ] FastAPI server with health check endpoint
- [ ] Configuration system with `.env` support
- [ ] Structured logging setup
- [ ] Docker & Docker Compose files

### Sprint 2 (Days 6-10): LLM Router & API
- [ ] LiteLLM integration with OpenAI
- [ ] LiteLLM integration with Anthropic
- [ ] Fallback mechanism implemented
- [ ] Chat endpoint with streaming (SSE)
- [ ] Model listing endpoint
- [ ] Error handling & retry logic

### Sprint 3 (Days 11-15): Frontend & Integration
- [ ] React + Vite project scaffolded
- [ ] Chat UI component with message history
- [ ] Real-time streaming display
- [ ] Model selector dropdown
- [ ] Markdown rendering in responses
- [ ] Typing indicator
- [ ] Dark mode support
- [ ] End-to-end integration testing

---

## 6. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|---|---|---|---|
| API key exposure | 🔴 High | Low | `.gitignore`, keyring, env validation |
| LLM provider outage | 🟡 Medium | Medium | Multi-provider fallback |
| Rate limiting by LLM providers | 🟡 Medium | Medium | Retry with backoff, user notification |
| Docker compatibility issues | 🟡 Medium | Low | Test on all 3 OS, use official images |
| Large response memory usage | 🟡 Medium | Low | Streaming responses, chunked processing |
| WebSocket connection drops | 🟢 Low | Medium | SSE over WebSocket for better reliability |

---

## 7. Dependencies on Future Phases

Phase 1 must be designed with the following forward-looking considerations:

| Future Need | Phase 1 Design Decision |
|---|---|
| Memory system (Phase 2) | Message storage interface abstracted behind a repository pattern |
| Voice input (Phase 3) | API accepts multipart/form-data, not just JSON |
| Automation (Phase 4) | Backend runs as a persistent service, not request-only |
| Auth & Governance (Phase 5) | Middleware hooks for auth checks, even if bypassed initially |
| Skills system (Phase 6) | Plugin-friendly architecture with clear extension points |
