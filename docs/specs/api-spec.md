# API Specification — Phase 1

> **Version:** 1.0 | **Base URL:** `http://localhost:8000` | **Format:** JSON + SSE

---

## Authentication

Phase 1 has **no authentication** (local-only). Auth middleware hooks are in place for Phase 5.

---

## Endpoints

### 1. Health Check

```
GET /api/health
```

**Response** `200 OK`:
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "uptime_seconds": 3600,
  "providers": {
    "openai": { "status": "available", "latency_ms": 120 },
    "anthropic": { "status": "available", "latency_ms": 95 },
    "ollama": { "status": "unavailable", "error": "Connection refused" }
  }
}
```

---

### 2. List Available Models

```
GET /api/models
```

**Query Parameters:**
| Param | Type | Default | Description |
|---|---|---|---|
| `provider` | string | `null` | Filter by provider name |

**Response** `200 OK`:
```json
{
  "models": [
    {
      "id": "gpt-4o",
      "name": "GPT-4o",
      "provider": "openai",
      "capabilities": ["text", "vision"],
      "max_tokens": 128000,
      "is_default": true
    },
    {
      "id": "claude-sonnet-4-20250514",
      "name": "Claude Sonnet 4",
      "provider": "anthropic",
      "capabilities": ["text"],
      "max_tokens": 200000,
      "is_default": false
    }
  ],
  "default_model": "gpt-4o"
}
```

---

### 3. Chat (Streaming SSE)

```
POST /api/chat
Content-Type: application/json
Accept: text/event-stream
```

**Request Body:**
```json
{
  "message": "مرحباً، عرفني عن نفسك",
  "model": "gpt-4o",
  "conversation_id": "conv_abc123",
  "history": [
    {
      "role": "user",
      "content": "مرحباً",
      "timestamp": "2026-05-08T23:00:00Z"
    },
    {
      "role": "assistant",
      "content": "أهلاً! كيف يمكنني مساعدتك؟",
      "timestamp": "2026-05-08T23:00:05Z"
    }
  ],
  "options": {
    "temperature": 0.7,
    "max_tokens": 4096,
    "stream": true
  }
}
```

**Request Schema:**
| Field | Type | Required | Description |
|---|---|---|---|
| `message` | string | ✅ | User's message text |
| `model` | string | ❌ | Model ID (defaults to system default) |
| `conversation_id` | string | ❌ | Conversation thread ID |
| `history` | Message[] | ❌ | Previous messages for context |
| `options.temperature` | float | ❌ | 0.0–2.0 (default: 0.7) |
| `options.max_tokens` | int | ❌ | Max response tokens (default: 4096) |
| `options.stream` | bool | ❌ | Enable streaming (default: true) |

**Response — Streaming (SSE):**
```
event: token
data: {"content": "أهلاً", "index": 0}

event: token
data: {"content": " بك", "index": 1}

event: token
data: {"content": "! أنا", "index": 2}

event: metadata
data: {"model": "gpt-4o", "provider": "openai"}

event: done
data: {"total_tokens": {"input": 150, "output": 85}, "duration_ms": 2300, "model": "gpt-4o"}
```

**SSE Event Types:**
| Event | Description |
|---|---|
| `token` | A chunk of the response text |
| `metadata` | Model/provider info (sent once at start) |
| `error` | An error occurred during streaming |
| `done` | Stream complete with usage stats |

**Response — Non-Streaming** `200 OK`:
```json
{
  "id": "msg_xyz789",
  "role": "assistant",
  "content": "أهلاً بك! أنا رفيقك الرقمي الشخصي...",
  "model": "gpt-4o",
  "provider": "openai",
  "usage": {
    "input_tokens": 150,
    "output_tokens": 85,
    "total_tokens": 235
  },
  "created_at": "2026-05-08T23:00:10Z"
}
```

---

### 4. Chat — Non-Streaming Alternative

```
POST /api/chat/sync
Content-Type: application/json
```

Same request body as `/api/chat`, but `options.stream` is forced to `false`. Returns full JSON response.

---

## Error Responses

All errors follow this format:

```json
{
  "error": {
    "code": "PROVIDER_UNAVAILABLE",
    "message": "OpenAI API is currently unreachable. Attempting fallback...",
    "details": {
      "provider": "openai",
      "fallback_attempted": true,
      "fallback_provider": "anthropic"
    }
  }
}
```

**Error Codes:**
| Code | HTTP Status | Description |
|---|---|---|
| `VALIDATION_ERROR` | 400 | Invalid request body |
| `MODEL_NOT_FOUND` | 404 | Requested model unavailable |
| `RATE_LIMITED` | 429 | Provider rate limit hit |
| `PROVIDER_UNAVAILABLE` | 502 | LLM provider unreachable |
| `ALL_PROVIDERS_DOWN` | 503 | No fallback available |
| `INTERNAL_ERROR` | 500 | Unexpected server error |

---

## Rate Limiting (Internal)

Phase 1 implements basic self-protection:
- Max 60 requests/minute per client
- Max message length: 32,000 characters
- Max history: 100 messages per request

---

## CORS Configuration

```python
origins = [
    "http://localhost:5173",    # Vite dev server
    "http://localhost:3000",    # Alternative dev port
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]
```
