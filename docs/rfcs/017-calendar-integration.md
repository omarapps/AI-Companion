# RFC-017: Calendar Integration & Natural Language Scheduling

> **Status:** Superseded — Local-Only Calendar  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Archived:** 2026-05-11  
> **Reason:** Replaced by local-only event system. Google Calendar integration is not needed. See `docs/specs/calendar-local-spec.md` for current design.

---

## Summary

**[ARCHIVED]** This RFC was a proposal for Google Calendar integration. The system now uses a 100% local events system with conflict detection, no external calendar vendors.

---

## Motivation

Calendar awareness is fundamental to a proactive companion:
1. "You have a meeting in 15 minutes" is more useful than any chat feature
2. "Schedule a meeting with Ahmed tomorrow at 3" should just work
3. The morning briefing needs today's events
4. Tasks with deadlines should align with calendar availability

---

## Design

### Calendar Data Flow

```
┌──────────────────────────────────────────────────┐
│               Calendar Service                    │
│                                                   │
│  ┌─────────────┐    ┌────────────────────────┐   │
│  │ Google Cal  │    │ Local Events (Phase 2) │   │
│  │ Provider    │    │ from memory/events DB  │   │
│  └──────┬──────┘    └───────────┬────────────┘   │
│         │                       │                 │
│         └───────────┬───────────┘                 │
│                     ▼                             │
│          ┌──────────────────┐                     │
│          │ Unified Calendar │                     │
│          │ View (merged)    │                     │
│          └──────────────────┘                     │
└──────────────────────────────────────────────────┘
```

**Key insight:** Phase 2 already stores events in the `events` table (extracted from conversation). Phase 4 merges these with Google Calendar events into a unified view.

### Natural Language → Event Parsing

```
User: "حدد اجتماع مع أحمد غداً الساعة 3 في المكتب"

Parsing result:
{
  "title": "اجتماع مع أحمد",
  "start_time": "2026-05-10T15:00:00+03:00",
  "end_time": "2026-05-10T16:00:00+03:00",     ← default 1h
  "location": "المكتب",
  "attendees": [],                                ← no email known
  "confidence": 0.95
}
```

Supported patterns (Arabic + English):
| Pattern | Example |
|---|---|
| Tomorrow + time | "غداً الساعة 3" → tomorrow 15:00 |
| Day name + time | "يوم الخميس من 2 إلى 4" → Thursday 14:00-16:00 |
| Date + time | "يوم 15 مايو الساعة 10 صباحاً" → May 15, 10:00 |
| Relative | "بعد ساعتين" → now + 2 hours |
| Duration | "لمدة نص ساعة" → 30 min event |
| All day | "إجازة يوم الأحد" → all-day event |

### Conflict Detection

```python
async def check_conflicts(new_event: CalendarEvent) -> list[CalendarEvent]:
    """Check if new event overlaps with existing events."""
    existing = await calendar_service.get_events_between(
        start=new_event.start_time - timedelta(minutes=15),
        end=new_event.end_time + timedelta(minutes=15),
    )
    
    conflicts = []
    for event in existing:
        if events_overlap(event, new_event):
            conflicts.append(event)
    
    return conflicts

# If conflicts found, notify user before creating:
# "⚠️ هذا الموعد يتعارض مع: اجتماع فريق العمل (2:30-3:30). هل تريد المتابعة؟"
```

### Meeting Prep Briefing

Before important meetings, generate a context summary:

```python
async def generate_meeting_prep(event: CalendarEvent) -> str:
    """Generate a pre-meeting briefing with relevant context."""
    
    # Gather context from memory
    attendee_facts = []
    for attendee in event.attendees:
        facts = await memory_service.search(attendee, limit=3)
        attendee_facts.extend(facts)
    
    # Related tasks
    related_tasks = await memory_service.get_tasks(
        tags=[event.title.lower()],
        status="open"
    )
    
    # Previous conversations about this topic
    relevant_memories = await memory_service.search(event.title, limit=5)
    
    prep = await llm_router.complete(
        messages=[{
            "role": "user",
            "content": f"""
Prepare a concise meeting briefing in Arabic:

Meeting: {event.title}
Time: {event.start_time}
Attendees: {event.attendees}

Related context:
{json.dumps([m.content for m in relevant_memories], ensure_ascii=False)}

Related tasks:
{json.dumps([t.title for t in related_tasks], ensure_ascii=False)}

Format: Key points to remember + open items to discuss.
"""
        }],
        model="gpt-4o-mini",
    )
    
    return prep.content
```

---

## Decision

Integrate **Google Calendar API** with OAuth2 for read/write access. Merge Google Calendar events with Phase 2 local events. Parse natural language into structured events using LLM. Detect conflicts before creation. Generate smart meeting prep briefings from memory context. Support both Arabic and English date/time expressions.
