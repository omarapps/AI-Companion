# RFC-022: Audit Logging & Parental Controls

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 5

---

## Summary

This RFC defines the audit logging infrastructure and parental control dashboard that gives guardians oversight of their children's interactions while respecting appropriate privacy boundaries.

---

## Motivation

1. **Transparency** — With proactive behaviors (Phase 4) and multiple users (Phase 5), every action must be traceable
2. **Parental oversight** — Guardians need to know what their children discuss, what was blocked, and usage patterns
3. **Trust building** — Detailed logs help users trust the system's decisions
4. **Compliance** — Child data protection requires audit trails

---

## Design

### Audit Architecture

```
Any system operation
    │
    ├──► AuditLogger.log(event)    ← Non-blocking, async
    │         │
    │         ▼
    │    ┌─────────────┐
    │    │ Async Queue  │    ← Batch writes for performance
    │    └──────┬──────┘
    │           ▼
    │    ┌──────────────┐
    │    │  SQLite DB    │    ← audit_log table
    │    └──────────────┘
    │
    └──► Continue operation (no delay)
```

### What Gets Logged vs. What Doesn't

| Logged | NOT Logged |
|---|---|
| Action type (login, chat, tool use) | Message content (privacy) |
| User ID and role | Email body text |
| Model used for LLM calls | File contents |
| Tool invoked + success/failure | Passwords or tokens |
| Permission check results | Internal system state |
| Content filter decisions + category | Full blocked message text |
| Timestamp and IP address | Geographic location |

### Parental Dashboard Design

```
Guardian Dashboard
    │
    ├──► Overview Tab
    │    ├── Children cards (avatar, name, status)
    │    ├── Today's usage summary per child
    │    └── Recent alerts (blocked content, long sessions)
    │
    ├──► Activity Tab (per child)
    │    ├── Usage heatmap (hours per day, last 7 days)
    │    ├── Topic distribution pie chart
    │    ├── Tools used (voice, files, calendar)
    │    └── Conversation count (NOT content)
    │
    ├──► Safety Tab
    │    ├── Blocked content attempts (topic, timestamp)
    │    ├── Content filter effectiveness stats
    │    └── Flagged sensitive topics
    │
    ├──► Permissions Tab
    │    ├── Current permissions grid
    │    ├── Quick toggles (microphone, web, files)
    │    └── Restriction editor (folders, domains)
    │
    └──► Reports Tab
         ├── Weekly report history
         ├── Generate report now button
         └── Report delivery settings
```

### Weekly Report Generation

Uses the APScheduler from Phase 4:

```python
# Registered in scheduler
scheduler.add_job(
    generate_weekly_reports,
    trigger='cron',
    day_of_week='fri',
    hour=20,
    id='weekly_guardian_report',
    replace_existing=True,
)

async def generate_weekly_reports():
    guardians = await user_repo.get_by_role(UserRole.GUARDIAN)
    
    for guardian in guardians:
        children = await user_repo.get_children(guardian.id)
        if not children:
            continue
        
        report_data = []
        for child in children:
            week_ago = datetime.utcnow() - timedelta(days=7)
            report_data.append({
                "name": child.display_name,
                "messages": await audit_repo.count(child.id, "chat_message", since=week_ago),
                "blocked": await audit_repo.count(child.id, "content_blocked", since=week_ago),
                "topics": await audit_repo.get_topic_summary(child.id, since=week_ago),
                "hours": await audit_repo.get_usage_hours(child.id, since=week_ago),
            })
        
        summary = await llm_router.complete(messages=[{
            "role": "user",
            "content": f"""Generate a concise Arabic weekly report for a parent:
            
Children data: {json.dumps(report_data, ensure_ascii=False)}

Include: usage summary, topics discussed, any concerns, positive highlights.
Tone: informative and reassuring, not surveillance-like."""
        }])
        
        await dispatcher.dispatch(Notification(
            type=NotificationType.SYSTEM,
            priority=NotificationPriority.MEDIUM,
            title="📊 التقرير الأسبوعي للأطفال",
            body=summary.content,
            data={"report_type": "weekly", "children": [c.id for c in children]},
        ))
```

### Privacy-Respecting Oversight

Key design principle: **summary-level oversight, not surveillance**.

| Guardian CAN see | Guardian CANNOT see |
|---|---|
| Number of messages sent | Actual message content |
| Topics discussed (categories) | Word-for-word conversations |
| Blocked content categories | The blocked message text |
| Usage time patterns | Real-time screen monitoring |
| Tools used (files, voice) | File contents accessed |
| Weekly trend reports | Live conversation streaming |

### Audit Retention & Pruning

```python
# Daily maintenance job (Phase 4 scheduler)
async def prune_audit_logs():
    retention = timedelta(days=config.AUDIT_RETENTION_DAYS)  # Default: 90
    cutoff = datetime.utcnow() - retention
    
    deleted = await audit_repo.delete_before(cutoff)
    logger.info(f"Pruned {deleted} audit entries older than {cutoff}")
```

---

## Decision

Implement **async audit logging** with batched writes to SQLite for zero-latency impact. Log actions and decisions, never content. Build a **parental dashboard** with 4 tabs (overview, activity, safety, permissions) showing summary-level information. Generate **weekly reports** via LLM in Arabic through the Phase 4 scheduler. Retain logs for 90 days with automatic pruning. Guardian oversight is summary-based — no surveillance of actual message content.
