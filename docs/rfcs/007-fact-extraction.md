# RFC-007: Fact Extraction & Knowledge Management

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-08  
> **Scope:** Phase 2

---

## Summary

This RFC defines how the system automatically extracts structured knowledge from conversations, manages knowledge lifecycle (create, update, conflict, expire), and handles the risk of hallucinated or incorrect extractions.

---

## Motivation

The core promise of a "persistent companion" is that it **learns about you over time**. Without automatic extraction, the user would need to manually tell the system everything — defeating the purpose.

But extraction carries risks:
- LLMs can **hallucinate facts** that were never stated
- Facts can become **outdated** (user changed jobs, moved cities)
- **Duplicate facts** can accumulate with slightly different wording
- **Contradictions** can arise when new info conflicts with old

This RFC addresses all these risks.

---

## Design

### Extraction Model Selection

```
                 ┌─────────────────────────┐
                 │    Model Selection       │
                 │                          │
                 │  Priority:               │
                 │  1. gpt-4o-mini (cheap)  │
                 │  2. claude-haiku (cheap)  │
                 │  3. Main chat model      │
                 │     (fallback)           │
                 └─────────────────────────┘
```

**Rationale:** Extraction is a background task. We use the cheapest available model to minimize costs. The task is structured (JSON output), so smaller models perform well.

### Knowledge Lifecycle

```
                     ┌─────────┐
                     │ EXTRACT │ LLM identifies new info
                     └────┬────┘
                          │
                     ┌────▼────┐
                     │VALIDATE │ Schema check + confidence filter
                     └────┬────┘
                          │
                     ┌────▼────┐
                     │ DEDUP   │ Check against existing facts
                     └────┬────┘
                          │
               ┌──────────┼──────────┐
               ▼          ▼          ▼
          ┌────────┐ ┌────────┐ ┌─────────┐
          │ INSERT │ │ UPDATE │ │CONFLICT │
          │ new    │ │existing│ │ flag for│
          │ fact   │ │ fact   │ │ review  │
          └────────┘ └────────┘ └─────────┘
                          │
                     ┌────▼────┐
                     │ ACTIVE  │ Fact is live in memory
                     └────┬────┘
                          │
               ┌──────────┼──────────┐
               ▼          ▼          ▼
          ┌────────┐ ┌────────┐ ┌─────────┐
          │ USER   │ │EXPIRED │ │SUPERSEDED│
          │DELETED │ │(TTL)   │ │(newer    │
          │        │ │        │ │ value)   │
          └────────┘ └────────┘ └─────────┘
```

### Conflict Resolution Rules

| Scenario | Rule |
|---|---|
| Same category+key, same value | Skip (already known) |
| Same category+key, new value, higher confidence | Update silently |
| Same category+key, new value, similar confidence | Update, log old value |
| Same category+key, new value, lower confidence | Keep old, flag for review |
| User explicitly says "my name is X" | Always override with confidence 1.0 |
| Semantically equivalent (different wording) | Skip (dedup via embedding similarity) |

### Temporal Facts

Some facts have natural expiration:

```python
TEMPORAL_CATEGORIES = {
    "context": {
        "current_project": timedelta(days=90),    # Projects change
        "current_focus": timedelta(days=30),       # Focus shifts
        "current_mood": timedelta(hours=24),       # Mood is transient
    },
    "work": {
        "company": timedelta(days=365),            # Jobs change yearly
        "team": timedelta(days=180),               # Team changes
    }
}

def get_expiry(category: str, key: str) -> Optional[datetime]:
    ttl = TEMPORAL_CATEGORIES.get(category, {}).get(key)
    if ttl:
        return datetime.utcnow() + ttl
    return None  # Permanent
```

---

## Anti-Hallucination Safeguards

### 1. Grounding Rule

The extraction prompt explicitly states: "Only extract information the user **directly stated or clearly implied**. Never infer beyond what is said."

### 2. Confidence Gating

Facts below 0.6 confidence are discarded unless explicitly requested.

### 3. Source Attribution

Every fact stores `source_message_id` — we can always trace back to the exact message that produced a fact. The Memory UI shows this provenance.

### 4. User Review Loop

The Memory UI lets users:
- See all facts with their sources
- Correct wrong facts
- Delete hallucinated facts
- Mark facts as "confirmed" (boosts confidence to 1.0)

### 5. Fact Audit Trail

The `extraction_log` table records every extraction attempt, making it possible to:
- Review what the LLM extracted
- Identify patterns of hallucination
- Tune the extraction prompt over time

---

## Handling Explicit Memory Commands

```python
MEMORY_COMMAND_PATTERNS = [
    # Arabic
    (r"تذكر\s+(?:أن|أنه|إن)\s+(.+)", "remember"),
    (r"احفظ\s+(.+)", "remember"),
    (r"لا\s+تنس[ى]?\s+(?:أن|أنه)?\s*(.+)", "remember"),
    (r"انس[ى]?\s+(?:أن|أنه)?\s*(.+)", "forget"),
    (r"احذف\s+(?:معلومة|حقيقة)\s*(.+)", "forget"),
    (r"ماذا\s+تعرف\s+عني", "list_facts"),
    (r"ما\s+(?:هي\s+)?المهام\s+المفتوحة", "list_tasks"),
    
    # English
    (r"remember\s+that\s+(.+)", "remember"),
    (r"forget\s+(?:that\s+)?(.+)", "forget"),
    (r"what\s+do\s+you\s+know\s+about\s+me", "list_facts"),
]

async def handle_memory_command(message: str) -> Optional[MemoryAction]:
    for pattern, action_type in MEMORY_COMMAND_PATTERNS:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            return MemoryAction(type=action_type, content=match.group(1))
    return None
```

---

## Decision

Use **LLM-based extraction with structured JSON output**, running asynchronously after each conversation turn. Implement deduplication via both exact key matching and semantic similarity. Store source attribution for every fact. Use temporal expiration for context-dependent facts. Provide full user control via the Memory UI.
