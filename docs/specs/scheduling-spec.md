# Scheduling & Notifications Specification — Phase 4

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09

---

## 1. Scheduler Architecture

```
┌─────────────────────────────────────────────┐
│              APScheduler Engine              │
│                                             │
│  ┌────────────────────────────────────────┐  │
│  │           Job Store (SQLite)           │  │
│  │  Persists jobs across server restarts  │  │
│  └────────────────────────────────────────┘  │
│                                             │
│  ┌─────────────┐  ┌─────────────────────┐   │
│  │ Triggers     │  │ Built-in Jobs       │   │
│  │              │  │                     │   │
│  │ • cron       │  │ • email_check       │   │
│  │ • interval   │  │ • calendar_remind   │   │
│  │ • date       │  │ • task_review       │   │
│  │              │  │ • file_watch        │   │
│  │              │  │ • morning_briefing  │   │
│  │              │  │ • daily_maintenance │   │
│  │              │  │ • rule_evaluator    │   │
│  └─────────────┘  └─────────────────────┘   │
│                                             │
│  ┌────────────────────────────────────────┐  │
│  │        Event Bus → Notification        │  │
│  │        Dispatcher                      │  │
│  └────────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

---

## 2. Built-in Scheduled Jobs

| Job ID | Trigger | Default Schedule | Description |
|---|---|---|---|
| `email_check` | interval | Every 10 minutes | Check for new emails |
| `calendar_remind` | interval | Every 5 minutes | Check upcoming meetings |
| `task_review` | interval | Every 60 minutes | Review overdue/stale tasks |
| `morning_briefing` | cron | 09:00 daily | Daily summary notification |
| `evening_summary` | cron | 21:00 daily | End-of-day recap |
| `daily_maintenance` | cron | 03:00 daily | DB cleanup, token refresh |
| `rule_evaluator` | interval | Every 5 minutes | Evaluate active user rules |
| `file_watcher` | continuous | Real-time (watchdog) | Monitor watched directories |

### 2.1 Scheduler Setup

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.executors.asyncio import AsyncIOExecutor

def create_scheduler(db_url: str) -> AsyncIOScheduler:
    jobstores = {
        'default': SQLAlchemyJobStore(url=db_url)
    }
    executors = {
        'default': AsyncIOExecutor()
    }
    job_defaults = {
        'coalesce': True,          # Merge missed runs into one
        'max_instances': 1,        # No concurrent runs of same job
        'misfire_grace_time': 300,  # 5 min grace period
    }
    
    scheduler = AsyncIOScheduler(
        jobstores=jobstores,
        executors=executors,
        job_defaults=job_defaults,
    )
    return scheduler
```

### 2.2 Job Registration

```python
async def register_default_jobs(scheduler: AsyncIOScheduler, config: AppConfig):
    """Register all built-in jobs on startup."""
    
    scheduler.add_job(
        check_emails,
        trigger='interval',
        minutes=config.EMAIL_CHECK_INTERVAL_MINUTES,
        id='email_check',
        replace_existing=True,
        name='Check emails',
    )
    
    scheduler.add_job(
        check_calendar_reminders,
        trigger='interval',
        minutes=5,
        id='calendar_remind',
        replace_existing=True,
        name='Calendar reminders',
    )
    
    scheduler.add_job(
        review_tasks,
        trigger='interval',
        minutes=60,
        id='task_review',
        replace_existing=True,
        name='Task review',
    )
    
    scheduler.add_job(
        morning_briefing,
        trigger='cron',
        hour=config.MORNING_BRIEFING_HOUR,
        minute=0,
        id='morning_briefing',
        replace_existing=True,
        name='Morning briefing',
    )
    
    scheduler.add_job(
        daily_maintenance,
        trigger='cron',
        hour=3,
        minute=0,
        id='daily_maintenance',
        replace_existing=True,
        name='Daily maintenance',
    )
```

---

## 3. Notification System

### 3.1 Notification Data Model

```python
class NotificationPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class NotificationType(str, Enum):
    EMAIL = "email"
    CALENDAR = "calendar"
    TASK = "task"
    FILE = "file"
    RULE = "rule"
    SYSTEM = "system"
    BRIEFING = "briefing"

class Notification(BaseModel):
    id: str = Field(default_factory=generate_id)
    type: NotificationType
    priority: NotificationPriority
    title: str
    body: str
    data: Optional[dict] = None     # Type-specific payload
    actions: list[dict] = []        # Actionable buttons
    source_job: Optional[str] = None
    is_read: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
```

### 3.2 Notification Database Table

```sql
CREATE TABLE notifications (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL DEFAULT 'default_user',
    type        TEXT NOT NULL,
    priority    TEXT NOT NULL DEFAULT 'medium',
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    data        TEXT,                -- JSON payload
    actions     TEXT,                -- JSON array of action buttons
    source_job  TEXT,
    is_read     BOOLEAN DEFAULT 0,
    is_dismissed BOOLEAN DEFAULT 0,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at  DATETIME
);

CREATE INDEX idx_notif_user_read ON notifications(user_id, is_read, created_at DESC);
CREATE INDEX idx_notif_type ON notifications(type, created_at DESC);
```

### 3.3 Notification Dispatcher

```python
class NotificationDispatcher:
    """Routes notifications to all active channels."""
    
    def __init__(self):
        self.channels: list[NotificationChannel] = [
            WebSocketChannel(),     # In-app real-time
            ToastChannel(),         # OS-level toast
            ChatInjectionChannel(), # Proactive chat message
        ]
    
    async def dispatch(self, notification: Notification):
        # Save to database first
        await self.db.save_notification(notification)
        
        # Dispatch to channels based on priority and user preferences
        for channel in self.channels:
            if await channel.should_send(notification):
                try:
                    await channel.send(notification)
                except Exception as e:
                    logger.warning(f"Channel {channel.name} failed: {e}")
```

### 3.4 WebSocket Channel

```python
# Backend: WebSocket endpoint
@router.websocket("/ws/notifications")
async def notification_websocket(websocket: WebSocket):
    await websocket.accept()
    connection_manager.add(websocket)
    
    try:
        while True:
            # Keep connection alive, receive ack messages
            data = await websocket.receive_text()
            if data.startswith("ack:"):
                notif_id = data.split(":")[1]
                await mark_notification_read(notif_id)
    except WebSocketDisconnect:
        connection_manager.remove(websocket)

class WebSocketChannel(NotificationChannel):
    async def send(self, notification: Notification):
        payload = {
            "type": "notification",
            "data": notification.model_dump()
        }
        await connection_manager.broadcast(json.dumps(payload))
```

### 3.5 OS Toast Channel

```python
from plyer import notification as toast

class ToastChannel(NotificationChannel):
    async def send(self, notif: Notification):
        # Only for HIGH/URGENT priority
        if notif.priority not in (NotificationPriority.HIGH, NotificationPriority.URGENT):
            return
        
        toast.notify(
            title=notif.title,
            message=notif.body[:256],  # Windows limit
            app_name="AI Companion",
            app_icon="assets/icon.ico",
            timeout=10,
        )
    
    async def should_send(self, notif: Notification) -> bool:
        # Respect quiet hours
        now = datetime.now().hour
        quiet_start = self.config.QUIET_HOURS_START  # e.g., 23
        quiet_end = self.config.QUIET_HOURS_END      # e.g., 7
        
        if quiet_start <= now or now < quiet_end:
            return notif.priority == NotificationPriority.URGENT
        
        return True
```

---

## 4. Notification API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/notifications` | List notifications (with filters) |
| PATCH | `/api/notifications/{id}/read` | Mark as read |
| PATCH | `/api/notifications/read-all` | Mark all as read |
| DELETE | `/api/notifications/{id}` | Dismiss notification |
| GET | `/api/notifications/unread-count` | Get unread count |
| WS | `/ws/notifications` | Real-time notification stream |

### Response Example

```json
{
  "notifications": [
    {
      "id": "notif_001",
      "type": "email",
      "priority": "high",
      "title": "إيميل عاجل من أحمد",
      "body": "موضوع: تحديث مشروع المساعد الشخصي — يطلب ردك قبل نهاية اليوم",
      "data": {
        "email_id": "msg_gmail_xyz",
        "sender": "ahmed@example.com",
        "subject": "تحديث مشروع المساعد الشخصي"
      },
      "actions": [
        {"label": "فتح الإيميل", "action": "open_email", "id": "msg_gmail_xyz"},
        {"label": "رد سريع", "action": "quick_reply", "id": "msg_gmail_xyz"}
      ],
      "is_read": false,
      "created_at": "2026-05-09T09:15:00Z"
    }
  ],
  "unread_count": 5,
  "total": 23
}
```

---

## 5. Morning Briefing Job

```python
async def morning_briefing():
    """Generate and send the daily morning briefing."""
    
    # Gather data
    today_events = await calendar_service.get_events_today()
    unread_emails = await email_service.get_unread_summary()
    open_tasks = await memory_service.get_tasks(status="open", sort="due_date")
    overdue_tasks = [t for t in open_tasks if t.due_date and t.due_date < datetime.utcnow()]
    
    # Build briefing with LLM
    briefing = await llm_router.complete(
        messages=[{
            "role": "user",
            "content": f"""
Generate a warm, concise morning briefing in Arabic based on:

Today's events: {json.dumps([e.model_dump() for e in today_events], ensure_ascii=False)}
Unread emails: {json.dumps(unread_emails, ensure_ascii=False)}
Open tasks: {json.dumps([t.model_dump() for t in open_tasks[:5]], ensure_ascii=False)}
Overdue tasks: {json.dumps([t.model_dump() for t in overdue_tasks], ensure_ascii=False)}

Format: Start with "صباح الخير!" then summarize key items.
"""
        }],
        model="gpt-4o-mini",
    )
    
    # Dispatch as notification + inject into chat
    notification = Notification(
        type=NotificationType.BRIEFING,
        priority=NotificationPriority.MEDIUM,
        title="📋 ملخص الصباح",
        body=briefing.content,
    )
    await dispatcher.dispatch(notification)
```

---

## 6. Configuration

```bash
# .env additions for Phase 4 — Scheduler
SCHEDULER_ENABLED=true
MORNING_BRIEFING_HOUR=9
EVENING_SUMMARY_HOUR=21
QUIET_HOURS_START=23
QUIET_HOURS_END=7
EMAIL_CHECK_INTERVAL_MINUTES=10
CALENDAR_CHECK_INTERVAL_MINUTES=5
TASK_REVIEW_INTERVAL_MINUTES=60
```
