# RFC-015: Background Scheduler & Event Bus

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 4

---

## Summary

This RFC defines the background job scheduler and internal event bus that power all proactive behaviors — email checking, calendar reminders, task reviews, and rule evaluation.

---

## Motivation

Up to Phase 3, the companion is purely **reactive**: it only does things when the user sends a message. Phase 4 introduces **proactive behaviors** — the system acts on its own, without being prompted:

- Checks email on a schedule
- Reminds about upcoming meetings
- Follows up on overdue tasks
- Monitors watched files
- Evaluates user-defined rules

This requires a reliable background execution engine.

---

## Design

### Why APScheduler

| Alternative | Why Rejected |
|---|---|
| Celery + Redis | Requires separate Redis server — too heavy for local-first |
| Python `threading.Timer` | No persistence, unreliable, no cron support |
| `asyncio.create_task` loops | No persistence across restarts, hard to manage |
| Cron (OS-level) | Not portable, hard to manage from app |
| **APScheduler** ✅ | Async-native, SQLite persistence, cron + interval triggers |

### Event Bus Architecture

```
Job executes → Produces Event
                    │
                    ▼
            ┌───────────────┐
            │   Event Bus   │
            │  (in-process) │
            └───────┬───────┘
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
   ┌─────────┐ ┌─────────┐ ┌─────────┐
   │Notif    │ │ Memory  │ │  Chat   │
   │Dispatch │ │ Update  │ │Injection│
   └─────────┘ └─────────┘ └─────────┘
```

```python
from asyncio import Queue
from typing import Callable, Awaitable

class EventBus:
    """Simple in-process async event bus."""
    
    def __init__(self):
        self._handlers: dict[str, list[Callable]] = {}
    
    def on(self, event_type: str, handler: Callable[..., Awaitable]):
        self._handlers.setdefault(event_type, []).append(handler)
    
    async def emit(self, event_type: str, data: dict):
        for handler in self._handlers.get(event_type, []):
            try:
                await handler(data)
            except Exception as e:
                logger.error(f"Event handler error for {event_type}: {e}")

# Usage:
event_bus = EventBus()
event_bus.on("email.new_urgent", notification_dispatcher.handle_urgent_email)
event_bus.on("email.new_urgent", memory_service.store_email_fact)
event_bus.on("calendar.reminder", notification_dispatcher.handle_reminder)
event_bus.on("task.overdue", notification_dispatcher.handle_overdue_task)
```

### Scheduler Lifecycle

```
Server starts (FastAPI lifespan)
    │
    ├──► Load scheduler with SQLite job store
    ├──► Register default jobs (if not already registered)
    ├──► Check for missed jobs (misfire grace: 5 min)
    ├──► Start scheduler
    │
    │   ... server running ...
    │
    ├──► Server shutdown signal (SIGTERM / Ctrl+C)
    ├──► Scheduler.shutdown(wait=True)  # Wait for running jobs
    └──► Clean exit
```

### Conflict Prevention

```python
job_defaults = {
    'coalesce': True,       # If job was missed 3 times, run only once
    'max_instances': 1,     # Never run 2 instances of same job simultaneously
    'misfire_grace_time': 300,  # 5 minutes to catch up
}
```

---

## Decision

Use **APScheduler (AsyncIO + SQLite job store)** for all background tasks. Jobs persist across restarts. An in-process **async Event Bus** decouples job execution from notification dispatch and memory updates. All proactive features register as scheduled jobs with configurable intervals.
