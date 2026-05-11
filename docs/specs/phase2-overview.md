# Phase 2 — Persistent Conversation & Memory: Overview Specification

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08  
> **Depends On:** Phase 1 (Foundation & Infrastructure)

---

## 1. Executive Summary

Phase 2 transforms the system from a stateless chatbot into a **persistent digital companion** that remembers everything. It adds a dual-layer memory system (structured SQLite + semantic ChromaDB), an automatic fact extraction engine that learns about the user from every conversation, and a dynamic prompt builder that weaves relevant memories into every response.

This is the phase that gives the system its **soul** — the continuity and personalization that makes it feel like a real companion rather than a disposable chat window.

---

## 2. Scope Boundaries

| In Scope | Out of Scope |
|---|---|
| SQLite database for structured memory | Voice/image input (Phase 3) |
| ChromaDB for semantic/vector memory | Email/calendar integration (Phase 4) |
| Automatic fact extraction from conversations | Multi-user support (Phase 5) |
| Dynamic system prompt with memory context | Full RAG on documents (Phase 6) |
| Conversation persistence across restarts | Multi-device sync (Phase 6) |
| Memory management UI in frontend | Advanced analytics/reporting |
| Context window management | |
| Message history pagination | |

---

## 3. Success Criteria

| # | Criterion | Measurable |
|---|---|---|
| 1 | **Persistence** | Close browser, reopen — full chat history is intact |
| 2 | **Recall** | Mention your name on Monday, ask "what's my name?" on Friday — correct answer |
| 3 | **Context** | Discuss a project today, reference it a week later — system recalls details |
| 4 | **Extraction** | After 10 messages, the system has extracted 3+ facts about the user automatically |
| 5 | **Relevance** | Memories injected into context are relevant to the current topic (>80% of the time) |
| 6 | **Management** | User can view, edit, and delete any stored memory from the UI |
| 7 | **Performance** | Memory retrieval adds < 500ms to response time |

---

## 4. System Context (Phase 2 Additions)

```
┌─────────────────────────────────────────────────────────────────┐
│                      User's Local Machine                       │
│                                                                 │
│  ┌──────────────┐    HTTP/SSE    ┌────────────────────────────┐ │
│  │   Frontend   │◄─────────────►│         Backend            │ │
│  │  (React)     │               │       (FastAPI)            │ │
│  │              │               │                            │ │
│  │ + Memory UI  │               │ ┌────────────────────────┐ │ │
│  │ + Fact View  │               │ │     ChatService        │ │ │
│  │              │               │ │  + MemoryService ←NEW  │ │ │
│  └──────────────┘               │ │  + ExtractionEngine    │ │ │
│                                 │ │  + PromptBuilder v2    │ │ │
│                                 │ └───────┬────────┬───────┘ │ │
│                                 │         │        │         │ │
│                                 │    ┌────▼──┐ ┌───▼────┐    │ │
│                                 │    │SQLite │ │ChromaDB│    │ │
│                                 │    │(facts,│ │(vector │    │ │
│                                 │    │ msgs) │ │ memory)│    │ │
│                                 │    └───────┘ └────────┘    │ │
│                                 └────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Memory Architecture Overview

The memory system has **three layers**:

```
┌─────────────────────────────────────────────────┐
│         Layer 1: Conversation History            │
│  Raw message log — every message ever sent       │
│  Storage: SQLite (messages table)                │
│  Retention: Permanent                            │
│  Access: Paginated, chronological                │
├─────────────────────────────────────────────────┤
│         Layer 2: Structured Knowledge            │
│  Extracted facts, tasks, events, preferences     │
│  Storage: SQLite (typed tables)                  │
│  Retention: Until user modifies/deletes          │
│  Access: Category-based queries                  │
├─────────────────────────────────────────────────┤
│         Layer 3: Semantic Memory                 │
│  Vector embeddings of important moments          │
│  Storage: ChromaDB (vector DB)                   │
│  Retention: Permanent with decay scoring         │
│  Access: Similarity search by current context    │
└─────────────────────────────────────────────────┘
```

### How They Work Together

```
User sends message
    │
    ├──► [1] Save to conversation history (SQLite)
    │
    ├──► [2] Retrieve relevant memories:
    │        ├── Recent messages (Layer 1, last N)
    │        ├── User facts & active tasks (Layer 2)
    │        └── Semantically similar past moments (Layer 3)
    │
    ├──► [3] Build dynamic system prompt with memories
    │
    ├──► [4] Send to LLM → Get response
    │
    ├──► [5] Save response to conversation history
    │
    └──► [6] Background: Extract new facts/tasks/events
              ├── Save to Layer 2 (structured)
              └── Embed important content to Layer 3 (semantic)
```

---

## 6. Non-Functional Requirements

### 6.1 Performance

| Metric | Target |
|---|---|
| Memory retrieval (all layers) | < 500ms total |
| Fact extraction (background) | < 3 seconds (async, non-blocking) |
| Vector similarity search | < 200ms for top-10 results |
| Database write (single record) | < 50ms |
| Conversation history load (100 msgs) | < 200ms |

### 6.2 Storage

| Metric | Estimate |
|---|---|
| SQLite DB size (1 year, heavy use) | ~50–100 MB |
| ChromaDB size (1 year, heavy use) | ~200–500 MB |
| Embedding model (local) | ~90 MB (all-MiniLM-L6-v2) |
| Total disk footprint | < 1 GB after 1 year |

### 6.3 Reliability

- SQLite with WAL mode for concurrent read/write safety
- ChromaDB persistent storage (not in-memory)
- Automatic database migrations for schema changes
- Backup/export capability for user data
- Graceful degradation: if ChromaDB fails, system works with SQLite only

---

## 7. Technology Decisions

| Component | Technology | Rationale |
|---|---|---|
| Structured DB | SQLite + aiosqlite | Zero-config, file-based, async support, perfect for local-first |
| ORM | SQLAlchemy 2.0 (async) | Industry standard, migration support via Alembic |
| Migrations | Alembic | Schema versioning, upgrade/downgrade |
| Vector DB | ChromaDB | Embedded (no separate server), Python-native, supports persistence |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | Fast, small (90MB), runs locally, good multilingual support |
| Background Tasks | asyncio tasks + simple queue | Lightweight, no external deps for Phase 2 |

---

## 8. Deliverables Checklist

### Sprint 1 (Days 1–7): Database & Conversation Persistence
- [ ] SQLite database setup with Alembic migrations
- [ ] Messages table with full CRUD operations
- [ ] Conversation history API endpoints
- [ ] Message persistence across server restarts
- [ ] Frontend loads history on page open

### Sprint 2 (Days 8–14): Structured Memory & Extraction
- [ ] User facts, preferences, tasks, events tables
- [ ] Extraction engine with LLM-based fact extraction
- [ ] Background extraction after each conversation turn
- [ ] Memory CRUD API endpoints
- [ ] Deduplication and conflict resolution for facts

### Sprint 3 (Days 15–21): Semantic Memory & Vector Store
- [ ] ChromaDB setup with persistent storage
- [ ] Embedding pipeline (message → vector → store)
- [ ] Semantic search: retrieve relevant past conversations
- [ ] Importance scoring for what gets embedded
- [ ] Memory decay / relevance weighting

### Sprint 4 (Days 22–28): Dynamic Prompt & Memory UI
- [ ] Dynamic system prompt builder v2 (context-aware)
- [ ] Context window budget management
- [ ] "My Memory" page in frontend
- [ ] View, edit, delete memories
- [ ] Memory source attribution ("learned from conversation on May 8")
- [ ] End-to-end integration testing

---

## 9. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|---|---|---|---|
| Extraction hallucinates false facts | 🔴 High | Medium | Confidence scoring + user review UI |
| ChromaDB corruption / data loss | 🔴 High | Low | Regular backups, fallback to SQLite-only |
| Embedding model too slow on CPU | 🟡 Medium | Medium | Use smallest model (MiniLM), batch embedding |
| Context window overflow | 🟡 Medium | High | Token budget system with priority-based trimming |
| Duplicate facts accumulating | 🟡 Medium | High | Deduplication engine + semantic similarity check |
| Arabic text embedding quality | 🟡 Medium | Medium | Test multilingual models, consider arabic-specific |
| Database grows too large | 🟢 Low | Low | Archival policy, compression, vacuum scheduling |

---

## 10. Dependencies on Future Phases

| Future Need | Phase 2 Design Decision |
|---|---|
| Multi-user (Phase 5) | All tables include `user_id` column (default: "default_user") |
| Email/Calendar (Phase 4) | Tasks & events tables are generic enough for external sources |
| Skills system (Phase 6) | Memory service exposes a clean API for skill consumption |
| Audit log (Phase 5) | Extraction actions are logged with source references |
| Full RAG (Phase 6) | ChromaDB setup is extensible for document embeddings |
