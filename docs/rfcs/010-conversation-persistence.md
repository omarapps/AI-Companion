# RFC-010: Conversation Persistence & History Management

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 2

---

## Summary

This RFC defines how the system transitions from ephemeral in-memory chat (Phase 1) to a fully persistent, server-stored conversation that survives browser refreshes, server restarts, and spans months or years.

---

## Motivation

The product vision states: "This is a **single continuous conversation** over time, not separate sessions." This requires:

1. Messages persist to disk (SQLite) immediately on send/receive
2. Frontend loads history from backend on page load (not localStorage)
3. History is paginated for performance (don't load 10,000 messages at once)
4. The "single conversation" model is the default, with room for multiple threads later

---

## Design

### Conversation Model

Phase 2 uses a **single active conversation** per user:

```python
async def get_or_create_active_conversation(user_id: str) -> Conversation:
    """Get the active conversation, or create one if none exists."""
    active = await repo.get_active_conversation(user_id)
    if active:
        return active
    
    return await repo.create_conversation(
        user_id=user_id,
        title="المحادثة الرئيسية",  # "Main Conversation"
        is_active=True,
    )
```

### Message Persistence Flow

```
User sends message
    │
    ├──► Frontend: optimistic UI update (show message immediately)
    │
    ├──► POST /api/chat → Backend
    │
    ├──► Backend: save user message to SQLite
    │         INSERT INTO messages (conversation_id, role, content, ...)
    │
    ├──► Backend: build context (with history from DB, not from request)
    │
    ├──► Backend: stream response from LLM
    │
    ├──► Backend: save assistant response to SQLite
    │         INSERT INTO messages (conversation_id, role, content, model, ...)
    │
    └──► Frontend: message now in DB — survives refresh
```

### Key Change from Phase 1

| Aspect | Phase 1 | Phase 2 |
|---|---|---|
| Message storage | Frontend state only | SQLite database |
| History source | Sent in each request | Loaded from DB on backend |
| On page refresh | Messages lost | Messages restored from DB |
| Context building | Frontend sends history | Backend reads from DB |
| Chat request body | Includes `history[]` | Only `message` + `conversation_id` |

### Updated Chat Request

```json
{
  "message": "مرحباً",
  "conversation_id": "conv_main_default_user",
  "model": "gpt-4o",
  "options": {
    "stream": true,
    "include_memory": true
  }
}
```

The `history` field is **removed** from the request. The backend loads history from the database.

---

## History Pagination

### Frontend Loading Strategy

```
Page loads → GET /api/conversations/{id}/messages?limit=50
         → Show last 50 messages
         → User scrolls up → Load 50 more (infinite scroll)
         → Continue until no more messages
```

### Cursor-Based Pagination

```
GET /api/conversations/{id}/messages?limit=50&before=2026-05-07T00:00:00Z
```

Returns messages **older than** the cursor timestamp. This is more efficient than offset-based pagination for append-only data.

### Frontend Implementation

```typescript
function useConversationHistory(conversationId: string) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [hasMore, setHasMore] = useState(true);
  const [isLoading, setIsLoading] = useState(false);
  const oldestTimestamp = useRef<string | null>(null);

  // Load initial messages
  useEffect(() => {
    loadMessages();
  }, [conversationId]);

  async function loadMessages(before?: string) {
    setIsLoading(true);
    const response = await api.getMessages(conversationId, {
      limit: 50,
      before,
    });
    
    if (before) {
      // Prepend older messages (scroll up)
      setMessages(prev => [...response.messages, ...prev]);
    } else {
      // Initial load
      setMessages(response.messages);
    }
    
    setHasMore(response.has_more);
    oldestTimestamp.current = response.messages[0]?.created_at || null;
    setIsLoading(false);
  }

  function loadOlder() {
    if (hasMore && !isLoading && oldestTimestamp.current) {
      loadMessages(oldestTimestamp.current);
    }
  }

  return { messages, hasMore, isLoading, loadOlder };
}
```

---

## Conversation Title Generation

Auto-generate titles from the first few messages:

```python
async def generate_title(messages: list[Message]) -> str:
    """Generate a short title for the conversation using LLM."""
    first_messages = messages[:4]
    content = "\n".join(f"{m.role}: {m.content[:100]}" for m in first_messages)
    
    title = await llm_router.complete(
        messages=[{
            "role": "user",
            "content": f"Generate a short title (max 6 words) for this conversation:\n{content}"
        }],
        model="gpt-4o-mini",
        max_tokens=20,
    )
    return title.strip('"').strip()
```

Title is generated after the 4th message and updated every 20 messages.

---

## Data Retention

| Data Type | Retention Policy |
|---|---|
| Messages | Permanent (user can delete individual or all) |
| Conversation metadata | Permanent |
| Extraction logs | 90 days (auto-cleanup) |

### Database Maintenance

```python
async def database_maintenance():
    """Run periodically (daily) to keep DB healthy."""
    # 1. Vacuum SQLite
    await db.execute("VACUUM")
    
    # 2. Clean up expired facts
    await db.execute(
        "UPDATE user_facts SET is_active = 0 WHERE expires_at < ?",
        [datetime.utcnow()]
    )
    
    # 3. Clean old extraction logs
    await db.execute(
        "DELETE FROM extraction_log WHERE created_at < ?",
        [datetime.utcnow() - timedelta(days=90)]
    )
    
    # 4. Update conversation stats
    await db.execute("""
        UPDATE conversations SET message_count = (
            SELECT COUNT(*) FROM messages WHERE conversation_id = conversations.id
        )
    """)
```

---

## Decision

Transition to **server-side message storage** in SQLite. The frontend sends only the current message; the backend loads history from the database. Use cursor-based pagination for efficient history loading. Auto-generate conversation titles. Run daily maintenance for cleanup.
