# RFC-006: Dual-Layer Memory System Architecture

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 2

---

## Summary

This RFC defines the dual-layer memory architecture: **structured memory** (SQLite) for typed data and **semantic memory** (ChromaDB) for meaning-based recall. Together, they give the companion both precision recall ("What's the user's name?") and fuzzy recall ("What did we discuss about web development?").

---

## Motivation

A stateless chatbot forgets everything between sessions. Our companion needs to:
1. **Remember conversations** across browser closures and server restarts
2. **Recall facts** the user shared (name, job, projects)
3. **Find relevant context** from past conversations using meaning, not keywords
4. **Distinguish importance** — not everything deserves to be remembered
5. **Allow user control** — edit or delete any stored memory

No single storage system handles all these needs well. A relational DB excels at structured queries but can't do "find similar topics". A vector DB excels at semantic search but can't do "list all open tasks sorted by due date".

---

## Design

### Why Two Layers

| Need | SQLite (Structured) | ChromaDB (Semantic) |
|---|---|---|
| "What's my name?" | ✅ Direct query on facts table | ❌ Overkill |
| "List open tasks" | ✅ SQL WHERE status='open' | ❌ Not queryable |
| "What did we discuss about coding?" | ❌ Needs full-text search | ✅ Semantic similarity |
| "When did I mention my brother?" | ❌ Keyword match only | ✅ Meaning-based recall |
| "Show all facts" | ✅ Simple SELECT | ❌ Not designed for listing |
| "Export my data" | ✅ Easy dump | ⚠️ Needs reconstruction |

### Interaction Pattern

```
                    ┌─────────────┐
                    │ MemoryService│ ← Single interface
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              ▼                         ▼
    ┌──────────────┐          ┌──────────────┐
    │  Structured   │          │   Semantic    │
    │  Repository   │          │  Repository   │
    │  (SQLite)     │          │  (ChromaDB)   │
    │               │          │               │
    │ • messages    │          │ • conv_memories│
    │ • user_facts  │          │ • user_knowledge│
    │ • tasks       │          │               │
    │ • events      │          │               │
    │ • preferences │          │               │
    └──────────────┘          └──────────────┘
```

### MemoryService Interface

```python
class MemoryService:
    """Unified memory interface for the entire application."""
    
    async def save_message(self, message: ChatMessage) -> None:
        """Save message to SQLite + embed to ChromaDB if important."""
        
    async def get_context_for_prompt(self, current_message: str) -> MemoryContext:
        """Retrieve relevant memories for building the system prompt."""
        
    async def extract_and_store(self, messages: list[ChatMessage]) -> ExtractionResult:
        """Extract facts/tasks/events and store in both layers."""
        
    async def search(self, query: str, limit: int = 10) -> list[MemoryResult]:
        """Semantic search across all memory layers."""
        
    # CRUD operations for structured data
    async def get_facts(self, category: str = None) -> list[UserFact]: ...
    async def add_fact(self, fact: UserFact) -> UserFact: ...
    async def update_fact(self, id: str, updates: dict) -> UserFact: ...
    async def delete_fact(self, id: str) -> None: ...
    # ... same pattern for tasks, events, preferences
```

### MemoryContext Object

```python
class MemoryContext(BaseModel):
    """Everything the prompt builder needs from memory."""
    user_facts: list[UserFact]           # Active facts about the user
    active_tasks: list[Task]             # Open tasks
    upcoming_events: list[Event]         # Next 7 days
    relevant_memories: list[MemoryResult] # Semantically similar past moments
    recent_messages: list[ChatMessage]   # Last N messages from conversation
    preferences: list[Preference]        # User preferences
    
    token_estimate: int                  # Estimated tokens this context will consume
```

---

## Data Consistency

### Write Path (both layers updated together)

```python
async def save_message(self, message: ChatMessage):
    async with self.db.transaction():
        # 1. Always save to SQLite
        await self.structured_repo.save_message(message)
        
        # 2. Conditionally embed to ChromaDB
        if self.should_embed(message):
            try:
                await self.semantic_repo.embed_message(message)
            except ChromaDBError:
                logger.warning("ChromaDB unavailable, skipping embedding")
                # Will be backfilled when ChromaDB recovers
```

### Recovery Strategy

If ChromaDB goes down, SQLite continues working. When ChromaDB recovers:

```python
async def backfill_embeddings(self):
    """Find messages saved to SQLite but not yet in ChromaDB."""
    unembedded = await self.structured_repo.get_messages_without_embeddings()
    for batch in chunk_list(unembedded, size=50):
        await self.semantic_repo.embed_batch(batch)
```

---

## Alternatives Considered

| Alternative | Why Rejected |
|---|---|
| SQLite only (with FTS5) | Full-text search isn't semantic — "coding" won't match "programming" |
| ChromaDB only | Can't do structured queries (list tasks, filter by status) |
| PostgreSQL + pgvector | Requires server process, too heavy for local-first |
| Redis + RedisSearch | Requires server, not persistent by default |
| Single in-memory store | Lost on restart, no persistence |

---

## Decision

Use **SQLite for structured data** and **ChromaDB for semantic search**, unified behind a single `MemoryService` interface. SQLite is the source of truth; ChromaDB is a derived index that can be rebuilt from SQLite if needed.
