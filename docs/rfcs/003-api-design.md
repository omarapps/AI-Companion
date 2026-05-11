# RFC-003: API Design & Streaming Protocol

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 1

---

## Summary

This RFC defines the REST API design patterns and the Server-Sent Events (SSE) streaming protocol used for real-time chat responses.

---

## Motivation

The chat experience requires real-time token streaming to feel responsive. Users should see the AI "typing" word by word, not wait 10+ seconds for a full response. We need a protocol that is:

1. **Simple** — No WebSocket complexity for Phase 1
2. **Reliable** — Auto-reconnect on connection drops
3. **Standardized** — Uses browser-native EventSource API
4. **Debuggable** — Easy to inspect with browser DevTools

---

## Design

### Why SSE over WebSocket

| Factor | SSE | WebSocket |
|---|---|---|
| Complexity | Simple (HTTP-based) | Complex (upgrade protocol) |
| Direction | Server → Client | Bidirectional |
| Reconnection | Built-in auto-reconnect | Must implement manually |
| Proxy/Firewall | Works through all proxies | May be blocked |
| Debugging | Standard HTTP in DevTools | Requires special tools |
| Our Need | One-way streaming (LLM → User) | Overkill for Phase 1 |

**Decision:** Use SSE for Phase 1. Evaluate WebSocket for Phase 4 (real-time notifications).

### SSE Protocol Design

#### Event Schema

```
event: <event_type>
data: <json_payload>
id: <optional_event_id>

```

#### Event Types

**1. `token` — Content chunk**
```
event: token
data: {"content": "Hello", "index": 0}
```

**2. `metadata` — Model info (sent once, first event)**
```
event: metadata
data: {"model": "gpt-4o", "provider": "openai", "request_id": "req_abc123"}
```

**3. `error` — Error during streaming**
```
event: error
data: {"code": "RATE_LIMITED", "message": "Rate limit reached, retrying...", "retry_in": 5}
```

**4. `done` — Stream complete (always last event)**
```
event: done
data: {"total_tokens": {"input": 150, "output": 85}, "duration_ms": 2300, "model": "gpt-4o"}
```

### Frontend Consumption

```typescript
async function streamChat(request: ChatRequest): AsyncGenerator<SSEEvent> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Accept': 'text/event-stream' },
    body: JSON.stringify(request),
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    
    const text = decoder.decode(value);
    // Parse SSE lines and yield events
    for (const event of parseSSE(text)) {
      yield event;
    }
  }
}
```

### Backend Implementation

```python
from fastapi.responses import StreamingResponse

@router.post("/api/chat")
async def chat(request: ChatRequest):
    if request.options.stream:
        return StreamingResponse(
            stream_chat(request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # Disable nginx buffering
            }
        )
    else:
        return await complete_chat(request)

async def stream_chat(request: ChatRequest):
    """Generator that yields SSE-formatted events."""
    yield format_sse("metadata", {"model": model, "provider": provider})
    
    async for token in llm_router.stream(messages, model):
        yield format_sse("token", {"content": token, "index": idx})
    
    yield format_sse("done", {"total_tokens": usage, "duration_ms": elapsed})

def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"
```

---

## REST API Conventions

### URL Structure
```
/api/{resource}          # Collection
/api/{resource}/{id}     # Individual item
/api/{resource}/{action} # Action on collection
```

### HTTP Methods
| Method | Usage |
|---|---|
| GET | Read-only queries |
| POST | Create resource or trigger action |
| PUT | Full resource replacement |
| PATCH | Partial update |
| DELETE | Remove resource |

### Response Envelope

**Success:**
```json
{
  "data": { ... },
  "meta": { "request_id": "...", "timestamp": "..." }
}
```

**Error:**
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": { ... }
  }
}
```

### Versioning Strategy

Phase 1 uses unversioned `/api/` prefix. If breaking changes are needed later, we'll add `/api/v2/` alongside the original.

---

## Connection Resilience

### Client-Side Retry
```typescript
const MAX_RETRIES = 3;
const RETRY_DELAYS = [1000, 3000, 5000]; // ms

async function chatWithRetry(request: ChatRequest) {
  for (let attempt = 0; attempt <= MAX_RETRIES; attempt++) {
    try {
      return await streamChat(request);
    } catch (error) {
      if (attempt === MAX_RETRIES) throw error;
      await sleep(RETRY_DELAYS[attempt]);
    }
  }
}
```

### Server-Side Timeout
- LLM request timeout: 120 seconds
- SSE keep-alive: Send comment every 15 seconds (`:keepalive\n\n`)
- Max response duration: 300 seconds

---

## Decision

Use **SSE via `fetch` + ReadableStream** (not `EventSource`) for streaming. This gives us POST request support (EventSource only supports GET) while maintaining the simplicity of the SSE protocol.
