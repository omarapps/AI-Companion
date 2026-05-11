# Phase 4 — Automation & Integrations: Overview Specification

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09  
> **Depends On:** Phase 1–3

---

## 1. Executive Summary

Phase 4 transforms the companion from a **reactive responder** into a **proactive partner**. The system now runs background tasks, monitors email and calendar, watches files, and alerts the user to important events — even when the chat window is closed. This is the phase where the companion truly starts to feel **alive**.

---

## 2. Scope Boundaries

| In Scope | Out of Scope |
|---|---|
| Background job scheduler (APScheduler) | External messaging (Telegram/Slack — Phase 6) |
| OS-level notifications (Windows toast) | SMS/WhatsApp notifications |
| In-app real-time notifications (WebSocket) | Complex workflow automation (Zapier-like) |
| Gmail API integration (OAuth2) | Sending emails on behalf of user (v2) |
| IMAP support for other providers | Multiple email accounts (v2) |
| Google Calendar read/write | Apple Calendar / Outlook (v2) |
| File/folder watching (watchdog) | Full file system indexing (Phase 6 RAG) |
| Natural language rules engine | Visual rule builder (v2) |
| Morning briefing / daily digest | Weekly/monthly analytics reports |

---

## 3. Success Criteria

| # | Criterion | Measurable |
|---|---|---|
| 1 | **Morning Briefing** | At 9 AM, system sends: "صباح الخير! لديك 3 اجتماعات ووصل 2 إيميل عاجل" |
| 2 | **Email Alert** | Urgent email arrives → toast notification within 2 minutes |
| 3 | **Meeting Reminder** | 15 minutes before meeting → reminder with agenda summary |
| 4 | **Task Follow-up** | Overdue task → system proactively asks about it |
| 5 | **File Watch** | New file in watched folder → system notifies user |
| 6 | **Natural Language Rule** | User says "إذا وصل إيميل من أحمد نبهني" → rule created and active |
| 7 | **Offline Resilience** | Notifications work even when browser tab is closed |

---

## 4. System Context (Phase 4 Additions)

```
┌─────────────────────────────────────────────────────────────────┐
│                      User's Local Machine                       │
│                                                                 │
│  ┌──────────────┐   WebSocket   ┌────────────────────────────┐ │
│  │   Frontend   │◄────────────►│         Backend            │ │
│  │ + Notif Panel│               │                            │ │
│  └──────────────┘               │ ┌────────────────────────┐ │ │
│                                 │ │    Scheduler ←NEW      │ │ │
│  ┌──────────────┐               │ │  ┌─────────────────┐   │ │ │
│  │ Windows Toast│◄──────────────│ │  │ Job: Email Check │   │ │ │
│  │ Notifications│               │ │  │ Job: Cal Remind  │   │ │ │
│  └──────────────┘               │ │  │ Job: Task Review │   │ │ │
│                                 │ │  │ Job: File Watch  │   │ │ │
│                                 │ │  │ Job: Rules Eval  │   │ │ │
│                                 │ │  └─────────────────┘   │ │ │
│                                 │ └────────────────────────┘ │ │
│                                 │                            │ │
│                                 │ ┌─────────┐ ┌───────────┐ │ │
│                                 │ │Gmail API│ │Google Cal │ │ │
│                                 │ └────┬────┘ └─────┬─────┘ │ │
│                                 └──────┼────────────┼────────┘ │
└────────────────────────────────────────┼────────────┼──────────┘
                                         │            │
                                    ┌────▼────────────▼────┐
                                    │   Google Cloud APIs   │
                                    │   (OAuth2 secured)    │
                                    └───────────────────────┘
```

---

## 5. Notification Delivery Channels

```
Event detected (email/calendar/task/file/rule)
    │
    ├──► Channel 1: In-App (WebSocket)
    │    └── Real-time notification panel in frontend
    │         Requires: browser tab open
    │
    ├──► Channel 2: OS Toast (Windows/macOS/Linux)
    │    └── Native notification even when browser closed
    │         Requires: backend running as service
    │
    └──► Channel 3: Chat Message (proactive)
         └── System injects message into conversation
              Shows on next chat open
```

---

## 6. Non-Functional Requirements

### 6.1 Performance

| Metric | Target |
|---|---|
| Scheduler tick accuracy | ± 30 seconds |
| Email check cycle | Every 5–10 minutes (configurable) |
| Calendar check cycle | Every 5 minutes |
| WebSocket notification delivery | < 1 second |
| Toast notification delivery | < 2 seconds |
| OAuth token refresh | Automatic, seamless |

### 6.2 Reliability

- Scheduler persists jobs across restarts (SQLite job store)
- Missed jobs (during downtime) execute on next startup
- OAuth tokens refresh automatically before expiry
- Graceful handling of API rate limits
- Network outage recovery with exponential backoff

---

## 7. Technology Decisions

| Component | Technology | Rationale |
|---|---|---|
| Job Scheduler | APScheduler 3.x | Mature, supports cron/interval/date triggers, SQLite job store |
| WebSocket | FastAPI WebSocket | Built-in, same server, no extra dependencies |
| OS Notifications | plyer (cross-platform) | Works on Windows/macOS/Linux |
| Email (Gmail) | google-api-python-client | Official SDK, full Gmail API |
| Email (IMAP) | aioimaplib | Async IMAP for non-Gmail providers |
| Calendar | Local SQLite events | 100% local event storage with conflict detection |
| File Watching | watchdog | Cross-platform file system events |
| OAuth2 | google-auth-oauthlib | Standard OAuth2 flow for Google APIs |

---

## 8. Deliverables (4 Sprints)

### Sprint 1 (Days 1–7): Scheduler & Notification System
- APScheduler setup with persistent job store
- WebSocket notification channel
- OS toast notifications (cross-platform)
- Notification data model and API
- In-app notification panel

### Sprint 2 (Days 8–14): Email Integration
- Google OAuth2 flow
- Gmail API: fetch, classify, summarize
- IMAP fallback for non-Gmail
- Periodic email check job
- Email notification rules

### Sprint 3 (Days 15–21): Calendar Integration
- Google Calendar API: read events
- Natural language event creation
- Meeting reminders (15min/5min)
- Daily briefing job
- Conflict detection

### Sprint 4 (Days 22–28): File Watching & Rules Engine
- Watchdog file monitor
- File change notifications
- Natural language rules parser
- Rules CRUD API and UI
- End-to-end integration testing

---

## 9. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|---|---|---|---|
| OAuth2 token expiry breaks email/cal | 🔴 High | Medium | Auto-refresh, clear re-auth prompt |
| Gmail API rate limits (250 quota units/sec) | 🟡 Medium | Low | Batch requests, respect quotas |
| Notification fatigue (too many alerts) | 🟡 Medium | High | Smart throttling, quiet hours, priority filtering |
| WebSocket disconnects | 🟡 Medium | Medium | Auto-reconnect with backoff |
| File watcher CPU usage on large dirs | 🟡 Medium | Medium | Limit watch depth, debounce events |
| Google OAuth security review required | 🟡 Medium | Low | Use "Testing" mode for personal use |

---

## 10. Background Service & Auto-Start (GAP-12 Fix)

> **README Reference:** Lines 192–193 — "عمل النظام كخدمة في الخلفية" and "بدء التشغيل تلقائياً مع تشغيل الجهاز"

### 10.1 Service Architecture

The backend must run as a persistent background process to support scheduled jobs (APScheduler), email checking, file watching, and proactive notifications — even when the user has not opened the browser.

```
OS Boot → Service Manager starts companion backend →
    FastAPI server on localhost:8000 →
    APScheduler starts all jobs →
    WebSocket ready for frontend connections →
    File watchers initialized →
    System tray icon shows status (Phase 6)
```

### 10.2 Platform-Specific Implementation

| Platform | Method | Tool |
|---|---|---|
| **Windows** | Windows Service wrapper | NSSM (Non-Sucking Service Manager) |
| **Linux** | systemd service unit | Native systemd |
| **macOS** | launchd agent | `.plist` in LaunchAgents |

### 10.3 Windows Setup (Primary Platform)

```powershell
# Install NSSM and register service
nssm install AICompanion "C:\ai-companion\venv\Scripts\python.exe" "-m" "uvicorn" "backend.main:app" "--host" "127.0.0.1" "--port" "8000"
nssm set AICompanion AppDirectory "C:\ai-companion"
nssm set AICompanion Start SERVICE_AUTO_START
nssm set AICompanion AppStdout "C:\ai-companion\logs\service.log"
nssm set AICompanion AppStderr "C:\ai-companion\logs\error.log"
nssm start AICompanion
```

### 10.4 Health Check & Auto-Recovery

```python
# Built-in health endpoint (Phase 1)
@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "uptime_seconds": time.time() - startup_time,
        "scheduler_running": scheduler.running,
        "active_jobs": len(scheduler.get_jobs()),
        "db_connected": await db.check_connection(),
    }
```

Service managers (NSSM/systemd) handle automatic restart on crash.

### 10.5 Configuration

```bash
SERVICE_HOST=127.0.0.1
SERVICE_PORT=8000
SERVICE_AUTO_START=true
SERVICE_LOG_DIR=./logs
```
