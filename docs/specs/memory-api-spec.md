# Memory API Specification — Phase 2

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. New API Endpoints Overview

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/conversations` | List conversations |
| GET | `/api/conversations/{id}/messages` | Get paginated message history |
| GET | `/api/memory/facts` | Get user facts |
| POST | `/api/memory/facts` | Manually add a fact |
| PATCH | `/api/memory/facts/{id}` | Update a fact |
| DELETE | `/api/memory/facts/{id}` | Delete a fact |
| GET | `/api/memory/tasks` | Get tasks |
| POST | `/api/memory/tasks` | Create a task |
| PATCH | `/api/memory/tasks/{id}` | Update a task |
| DELETE | `/api/memory/tasks/{id}` | Delete a task |
| GET | `/api/memory/events` | Get events |
| POST | `/api/memory/events` | Create an event |
| PATCH | `/api/memory/events/{id}` | Update an event |
| DELETE | `/api/memory/events/{id}` | Delete an event |
| GET | `/api/memory/preferences` | Get preferences |
| PUT | `/api/memory/preferences` | Set a preference |
| GET | `/api/memory/search` | Semantic search across memories |
| GET | `/api/memory/stats` | Memory statistics |
| POST | `/api/memory/export` | Export all memory data |
| DELETE | `/api/memory/purge` | Delete all memory data |

---

## 2. Endpoint Details

### 2.1 Conversations

#### List Conversations

```
GET /api/conversations?limit=20&offset=0&active_only=true
```

**Response** `200 OK`:
```json
{
  "conversations": [
    {
      "id": "conv_abc123",
      "title": "مناقشة مشروع المساعد الشخصي",
      "summary": "تحدثنا عن بنية المشروع وخطة التنفيذ",
      "message_count": 45,
      "created_at": "2026-05-01T10:00:00Z",
      "updated_at": "2026-05-08T23:00:00Z",
      "is_active": true
    }
  ],
  "total": 1,
  "has_more": false
}
```

#### Get Message History (Paginated)

```
GET /api/conversations/{id}/messages?limit=50&before=2026-05-08T00:00:00Z
```

**Response** `200 OK`:
```json
{
  "messages": [
    {
      "id": "msg_xyz",
      "role": "user",
      "content": "مرحباً، أريد مناقشة المشروع",
      "model": null,
      "provider": null,
      "token_count": 15,
      "created_at": "2026-05-08T23:00:00Z"
    },
    {
      "id": "msg_abc",
      "role": "assistant",
      "content": "أهلاً! بالتأكيد، ما الذي تريد مناقشته؟",
      "model": "gpt-4o",
      "provider": "openai",
      "token_count": 22,
      "created_at": "2026-05-08T23:00:05Z"
    }
  ],
  "total": 45,
  "has_more": true,
  "next_cursor": "2026-05-07T23:59:59Z"
}
```

---

### 2.2 User Facts

#### List Facts

```
GET /api/memory/facts?category=personal&active_only=true
```

**Response** `200 OK`:
```json
{
  "facts": [
    {
      "id": "fact_001",
      "category": "personal",
      "key": "name",
      "value": "أحمد",
      "confidence": 0.95,
      "source_summary": "ذُكر في محادثة يوم 1 مايو 2026",
      "learned_at": "2026-05-01T10:05:00Z",
      "updated_at": "2026-05-01T10:05:00Z",
      "expires_at": null
    },
    {
      "id": "fact_002",
      "category": "work",
      "key": "current_project",
      "value": "مشروع المساعد الشخصي الذكي — بناء رفيق رقمي محلي",
      "confidence": 0.90,
      "source_summary": "استُخلص من محادثة يوم 8 مايو 2026",
      "learned_at": "2026-05-08T23:30:00Z",
      "updated_at": "2026-05-08T23:30:00Z",
      "expires_at": null
    }
  ],
  "total": 15,
  "categories": ["personal", "work", "technical", "interest"]
}
```

#### Create Fact Manually

```
POST /api/memory/facts
Content-Type: application/json
```
```json
{
  "category": "personal",
  "key": "birthday",
  "value": "15 مارس 1994",
  "confidence": 1.0
}
```

#### Update Fact

```
PATCH /api/memory/facts/{id}
```
```json
{
  "value": "أحمد محمد",
  "confidence": 1.0
}
```

#### Delete Fact

```
DELETE /api/memory/facts/{id}
```

**Response** `200 OK`:
```json
{
  "deleted": true,
  "id": "fact_001",
  "message": "Fact 'name' has been deleted"
}
```

---

### 2.3 Tasks

#### List Tasks

```
GET /api/memory/tasks?status=open&priority=high&sort=due_date
```

**Response** `200 OK`:
```json
{
  "tasks": [
    {
      "id": "task_001",
      "title": "إنهاء تصميم قاعدة البيانات",
      "description": "تصميم جداول الذاكرة والمهام",
      "status": "in_progress",
      "priority": "high",
      "due_date": "2026-05-10T00:00:00Z",
      "tags": ["تقني", "مشروع المساعد"],
      "source_summary": "ذُكر في محادثة يوم 8 مايو",
      "created_at": "2026-05-08T23:35:00Z"
    }
  ],
  "total": 5,
  "by_status": { "open": 3, "in_progress": 1, "done": 8, "cancelled": 0 }
}
```

#### Create Task

```
POST /api/memory/tasks
```
```json
{
  "title": "مراجعة كود الباكند",
  "priority": "medium",
  "due_date": "2026-05-12T00:00:00Z",
  "tags": ["تقني"]
}
```

#### Update Task

```
PATCH /api/memory/tasks/{id}
```
```json
{
  "status": "done",
  "completed_at": "2026-05-09T15:00:00Z"
}
```

---

### 2.4 Events

#### List Events

```
GET /api/memory/events?from=2026-05-08&to=2026-05-15
```

**Response** `200 OK`:
```json
{
  "events": [
    {
      "id": "evt_001",
      "title": "اجتماع مراجعة المشروع",
      "start_time": "2026-05-10T14:00:00Z",
      "end_time": "2026-05-10T15:00:00Z",
      "location": "Google Meet",
      "source_summary": "ذُكر في محادثة يوم 8 مايو"
    }
  ],
  "total": 3
}
```

---

### 2.5 Semantic Search

```
GET /api/memory/search?q=ما%20هي%20لغات%20البرمجة%20التي%20أفضلها&limit=5
```

**Response** `200 OK`:
```json
{
  "results": [
    {
      "type": "message",
      "content": "أنا أفضل Python وTypeScript، وأستخدمهم يومياً",
      "relevance_score": 0.89,
      "source": {
        "conversation_id": "conv_abc",
        "message_id": "msg_xyz",
        "date": "2026-05-03T14:20:00Z"
      }
    },
    {
      "type": "fact",
      "content": "technical/languages: Python, TypeScript",
      "relevance_score": 0.85,
      "source": {
        "fact_id": "fact_010",
        "learned_at": "2026-05-03T14:20:00Z"
      }
    }
  ],
  "query_embedding_time_ms": 45,
  "search_time_ms": 120
}
```

---

### 2.6 Memory Statistics

```
GET /api/memory/stats
```

**Response** `200 OK`:
```json
{
  "total_messages": 342,
  "total_facts": 28,
  "total_tasks": { "open": 5, "done": 12, "total": 17 },
  "total_events": { "upcoming": 3, "past": 8, "total": 11 },
  "total_preferences": 6,
  "vector_store": {
    "total_embeddings": 156,
    "storage_size_mb": 12.5
  },
  "database_size_mb": 8.2,
  "oldest_message": "2026-05-01T10:00:00Z",
  "newest_message": "2026-05-08T23:45:00Z"
}
```

---

## 3. Modified Chat Endpoint

The existing `POST /api/chat` from Phase 1 is **modified** in Phase 2:

### Changes:
1. Messages are automatically **saved** to the database
2. **Conversation history** is loaded from DB (not sent by frontend)
3. **Memory context** is injected into the system prompt
4. **Extraction** runs asynchronously after each response

### Updated Request:
```json
{
  "message": "ما آخر أخبار مشروعنا؟",
  "model": "gpt-4o",
  "conversation_id": "conv_abc123",
  "options": {
    "temperature": 0.7,
    "stream": true,
    "include_memory": true,
    "memory_limit": 10
  }
}
```

**New fields:**
- `include_memory` (bool): Inject relevant memories into context (default: `true`)
- `memory_limit` (int): Max memories to include (default: `10`)

### Updated SSE Events:

New event type — `memory` (sent before first token):
```
event: memory
data: {"memories_used": 5, "facts_injected": 3, "relevant_messages": 2}
```

---

## 4. Error Codes (New)

| Code | HTTP Status | Description |
|---|---|---|
| `CONVERSATION_NOT_FOUND` | 404 | Conversation ID doesn't exist |
| `FACT_NOT_FOUND` | 404 | Fact ID doesn't exist |
| `TASK_NOT_FOUND` | 404 | Task ID doesn't exist |
| `EVENT_NOT_FOUND` | 404 | Event ID doesn't exist |
| `DUPLICATE_FACT` | 409 | Fact with same category/key already exists |
| `MEMORY_EXPORT_FAILED` | 500 | Failed to export memory data |
| `VECTOR_STORE_ERROR` | 503 | ChromaDB is unavailable |
