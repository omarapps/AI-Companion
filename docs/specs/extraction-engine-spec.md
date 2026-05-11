# Extraction Engine Specification — Phase 2

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. Purpose

The Extraction Engine automatically analyzes conversations and extracts structured knowledge: **facts** about the user, **tasks** they mentioned, **events/appointments**, and **preferences**. This runs asynchronously after each conversation turn so the user never waits for it.

---

## 2. Architecture

```
Message saved to DB
        │
        ▼ (async background task)
┌───────────────────────────────────┐
│        Extraction Engine          │
│                                   │
│  ┌─────────────┐                  │
│  │ Batch Buffer │ Collects last   │
│  │              │ N messages      │
│  └──────┬──────┘                  │
│         ▼                         │
│  ┌─────────────┐                  │
│  │ LLM Extract │ Structured      │
│  │   Prompt    │ JSON output     │
│  └──────┬──────┘                  │
│         ▼                         │
│  ┌─────────────┐                  │
│  │ Validator   │ Schema check +  │
│  │             │ confidence      │
│  └──────┬──────┘                  │
│         ▼                         │
│  ┌─────────────┐                  │
│  │ Dedup Check │ vs existing     │
│  │             │ facts in DB     │
│  └──────┬──────┘                  │
│         ▼                         │
│  ┌─────────────────────┐          │
│  │ Save to DB + Log    │          │
│  │ facts/tasks/events  │          │
│  └─────────────────────┘          │
└───────────────────────────────────┘
```

---

## 3. Extraction Prompt

The engine sends a structured extraction prompt to the LLM:

```python
EXTRACTION_SYSTEM_PROMPT = """
You are a memory extraction assistant. Analyze the conversation below and extract 
structured information. Return ONLY valid JSON. Do not include information that was 
already known before this conversation.

Extract the following categories:

1. **facts**: Personal information about the user (name, job, family, interests, etc.)
2. **tasks**: Action items, todos, or commitments the user mentioned
3. **events**: Appointments, meetings, deadlines, or scheduled activities
4. **preferences**: User preferences about how they want to be treated or how the system should behave

For each extracted item, assign a confidence score (0.0 to 1.0):
- 1.0 = User explicitly stated this
- 0.8 = Strongly implied
- 0.6 = Reasonably inferred
- 0.4 = Weak inference (include but flag)

Rules:
- Only extract NEW information from this conversation segment
- Do NOT hallucinate or infer beyond what is said
- Support Arabic and English text
- For tasks, try to infer priority and due dates if mentioned
- For events, extract dates and times in ISO 8601 format
- If no new information is found, return empty arrays

Return format:
{
  "facts": [
    {"category": "...", "key": "...", "value": "...", "confidence": 0.9}
  ],
  "tasks": [
    {"title": "...", "description": "...", "priority": "...", "due_date": "...", "confidence": 0.8}
  ],
  "events": [
    {"title": "...", "start_time": "...", "end_time": "...", "location": "...", "confidence": 0.9}
  ],
  "preferences": [
    {"domain": "...", "key": "...", "value": "...", "confidence": 0.7}
  ]
}
"""
```

### Input to LLM

```python
extraction_input = {
    "system": EXTRACTION_SYSTEM_PROMPT,
    "user": f"""
Known facts about the user:
{json.dumps(existing_facts, ensure_ascii=False)}

Recent conversation (last {N} messages):
{formatted_messages}

Extract any NEW information from this conversation.
"""
}
```

---

## 4. Extraction Pipeline

### 4.1 When to Extract

| Trigger | Batch Size | Notes |
|---|---|---|
| After every assistant response | Last 4 messages (2 user + 2 assistant) | Normal extraction |
| After 10 messages accumulate | Last 10 messages | Deep extraction (catches missed items) |
| On user command: "تذكر أن..." | Single message | Explicit memory save |

### 4.2 Deduplication Logic

```python
async def deduplicate_fact(new_fact: ExtractedFact, existing_facts: list[UserFact]) -> Action:
    """
    Determine what to do with a newly extracted fact.
    
    Returns one of:
    - INSERT: New fact, save it
    - UPDATE: Existing fact with new value, update it
    - SKIP: Already known, do nothing
    - CONFLICT: Contradicts existing fact, flag for review
    """
    for existing in existing_facts:
        if existing.category == new_fact.category and existing.key == new_fact.key:
            if existing.value == new_fact.value:
                return Action.SKIP
            
            # Same key, different value — check if update or conflict
            if new_fact.confidence >= existing.confidence:
                return Action.UPDATE  # Newer info with higher confidence
            else:
                return Action.CONFLICT  # Flag for user review
    
    # Check semantic similarity with existing facts
    similar = await vector_search(new_fact.value, threshold=0.92)
    if similar:
        return Action.SKIP  # Semantically equivalent fact exists
    
    return Action.INSERT
```

### 4.3 Confidence Thresholds

| Confidence | Action |
|---|---|
| ≥ 0.8 | Save automatically |
| 0.6 – 0.79 | Save but mark as "needs confirmation" |
| 0.4 – 0.59 | Save only if user explicitly asked to remember |
| < 0.4 | Discard |

---

## 5. Extraction Output Schema

```python
class ExtractionResult(BaseModel):
    facts: list[ExtractedFact] = []
    tasks: list[ExtractedTask] = []
    events: list[ExtractedEvent] = []
    preferences: list[ExtractedPreference] = []

class ExtractedFact(BaseModel):
    category: str
    key: str
    value: str
    confidence: float = Field(ge=0.0, le=1.0)

class ExtractedTask(BaseModel):
    title: str
    description: Optional[str] = None
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    due_date: Optional[datetime] = None
    confidence: float = Field(ge=0.0, le=1.0)

class ExtractedEvent(BaseModel):
    title: str
    start_time: datetime
    end_time: Optional[datetime] = None
    location: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)

class ExtractedPreference(BaseModel):
    domain: str
    key: str
    value: str
    confidence: float = Field(ge=0.0, le=1.0)
```

---

## 6. Explicit Memory Commands

The user can explicitly instruct the system to remember or forget:

| User Says | Action |
|---|---|
| "تذكر أن اسمي أحمد" | Direct fact insert with confidence 1.0 |
| "تذكر أن عندي اجتماع غداً الساعة 3" | Direct event insert |
| "أضف مهمة: مراجعة الكود" | Direct task insert |
| "انسَ أن ..." / "احذف معلومة ..." | Soft-delete fact |
| "ماذا تعرف عني؟" | List all active facts |
| "ما المهام المفتوحة؟" | List open tasks |

These are detected via intent classification in the ChatService before routing to LLM.

---

## 7. Model Selection for Extraction

| Consideration | Choice |
|---|---|
| Primary model | Cheapest available (GPT-4o-mini or Claude Haiku) |
| JSON reliability | Prefer models with structured output / JSON mode |
| Fallback | Use main chat model if cheap model unavailable |
| Token budget | Max 1000 tokens input, 500 tokens output per extraction |
| Cost control | Track extraction token usage separately in logs |

---

## 8. Performance Budget

| Metric | Target |
|---|---|
| Extraction latency | < 3 seconds |
| Extraction frequency | Max once per user message |
| Token cost per extraction | ~500–1500 tokens total |
| Background task queue depth | Max 5 pending extractions |
| Retry on failure | 1 retry after 5 seconds, then skip |

---

## 9. Productivity Intelligence (GAP-4 Fix)

> **README Reference:** Lines 154–158 — Priority suggestions, goal decomposition, habit tracking  
> **Gap:** These 3 features were described in README but had no spec coverage.

### 9.1 Priority Suggestion Engine

```python
class PrioritySuggestionService:
    async def suggest_priorities(self, user_id: str) -> list[PrioritizedTask]:
        """Analyze open tasks and suggest priority ordering."""
        open_tasks = await task_repo.get_open(user_id)
        upcoming_events = await event_repo.get_upcoming(user_id, days=3)
        
        prompt = f"""
Analyze these open tasks and suggest a priority order.
Consider: deadlines, dependencies, importance, and upcoming events.

Tasks: {json.dumps([t.dict() for t in open_tasks], ensure_ascii=False)}
Upcoming events: {json.dumps([e.dict() for e in upcoming_events], ensure_ascii=False)}

Return JSON: [
  {{"task_id": "...", "suggested_priority": "high/medium/low", "reason": "...", "suggested_order": 1}}
]
"""
        result = await llm_router.complete(messages=[{"role": "user", "content": prompt}])
        return [PrioritizedTask(**t) for t in json.loads(result.content)]
```

### 9.2 Goal Decomposition

```python
class GoalDecomposer:
    async def decompose(self, goal: str, user_id: str) -> list[ExtractedTask]:
        """Break a high-level goal into actionable sub-tasks."""
        user_context = await memory_service.get_user_summary(user_id)
        
        prompt = f"""
Break this goal into 3-7 actionable sub-tasks.
Goal: "{goal}"
User context: {user_context}

For each sub-task include: title, description, estimated_hours, suggested_order.
Return JSON array of tasks.
"""
        result = await llm_router.complete(messages=[{"role": "user", "content": prompt}])
        sub_tasks = json.loads(result.content)
        
        # Save all sub-tasks to DB
        for i, task_data in enumerate(sub_tasks):
            task = ExtractedTask(
                title=task_data["title"],
                description=task_data.get("description"),
                priority="medium",
                parent_goal=goal,
                order=i + 1,
                confidence=1.0,
            )
            await task_repo.create(task, user_id)
        
        return sub_tasks
```

### 9.3 Habit & Behavior Tracking

```python
class HabitTracker:
    async def analyze_patterns(self, user_id: str) -> list[HabitPattern]:
        """Detect recurring behaviors from conversation and task history."""
        # Get last 30 days of activity
        month_ago = datetime.utcnow() - timedelta(days=30)
        messages = await message_repo.get_since(user_id, month_ago)
        tasks = await task_repo.get_since(user_id, month_ago)
        
        prompt = f"""
Analyze this user's activity over the last 30 days.
Identify recurring patterns, habits, and behaviors.

Message count by day: {json.dumps(self._count_by_day(messages))}
Task topics: {json.dumps(self._extract_topics(tasks))}
Active hours: {json.dumps(self._active_hours(messages))}

Return JSON: [
  {{"habit": "...", "frequency": "daily/weekly", "trend": "improving/stable/declining", "insight": "..."}}
]
"""
        result = await llm_router.complete(messages=[{"role": "user", "content": prompt}])
        return [HabitPattern(**h) for h in json.loads(result.content)]

class HabitPattern(BaseModel):
    habit: str
    frequency: Literal["daily", "weekly", "occasional"]
    trend: Literal["improving", "stable", "declining"]
    insight: str
```

### 9.4 Daily/Weekly Accomplishment Summary

```python
async def generate_accomplishment_summary(user_id: str, period: str = "daily") -> str:
    """Summarize what the user accomplished today or this week."""
    if period == "daily":
        since = datetime.utcnow().replace(hour=0, minute=0)
    else:
        since = datetime.utcnow() - timedelta(days=7)
    
    completed_tasks = await task_repo.get_completed_since(user_id, since)
    events_attended = await event_repo.get_past(user_id, since)
    
    summary = await llm_router.complete(messages=[{
        "role": "user",
        "content": f"""Generate a brief {period} accomplishment summary in Arabic:
Completed tasks: {json.dumps([t.title for t in completed_tasks], ensure_ascii=False)}
Events: {json.dumps([e.title for e in events_attended], ensure_ascii=False)}
Tone: encouraging and supportive."""
    }])
    return summary.content
```

### 9.5 Productivity API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/tasks/priorities` | Get suggested task priorities |
| POST | `/api/tasks/decompose` | Decompose goal into sub-tasks |
| GET | `/api/habits` | Get detected habit patterns |
| GET | `/api/summary/daily` | Today's accomplishments |
| GET | `/api/summary/weekly` | This week's accomplishments |
