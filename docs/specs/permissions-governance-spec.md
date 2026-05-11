# Permissions, Content Filtering & Audit Log Specification — Phase 5

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09

---

## 1. Permissions System (RBAC)

### 1.1 Permission Data Model

```python
class PermissionLevel(str, Enum):
    ALLOWED = "allowed"           # Always permitted
    ASK = "ask"                   # Prompt user for confirmation
    RESTRICTED = "restricted"     # Allowed with limits
    DENIED = "denied"             # Never permitted

class Permission(BaseModel):
    id: str = Field(default_factory=generate_id)
    user_id: str
    resource: str                 # e.g., "email", "files", "microphone"
    action: str                   # e.g., "read", "write", "execute"
    level: PermissionLevel
    restrictions: Optional[dict] = None  # e.g., {"folders": ["/docs"]}
    granted_by: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### 1.2 Permission Resources & Actions

| Resource | Actions | Description |
|---|---|---|
| `chat` | `send`, `view_history` | Basic conversation |
| `memory` | `read`, `write`, `delete` | Memory access |
| `email` | `read`, `classify` | Email integration |
| `calendar` | `read`, `write` | Calendar access |
| `files` | `read`, `upload` | File system access |
| `microphone` | `record` | Voice recording |
| `camera` | `capture` | Future: camera access |
| `web` | `search`, `browse` | Internet access |
| `notifications` | `receive`, `manage` | Notification control |
| `commands` | `execute` | System command execution |
| `automation` | `rules_manage`, `rules_view` | Rules engine |
| `admin` | `users`, `settings`, `audit` | Administration |

### 1.3 Default Permissions by Role

```python
ROLE_DEFAULTS = {
    "admin": {
        # All resources: ALLOWED
        "*": PermissionLevel.ALLOWED,
    },
    "guardian": {
        "chat": PermissionLevel.ALLOWED,
        "memory": PermissionLevel.ALLOWED,
        "email": PermissionLevel.ALLOWED,
        "calendar": PermissionLevel.ALLOWED,
        "files": PermissionLevel.ALLOWED,
        "microphone": PermissionLevel.ALLOWED,
        "web": PermissionLevel.ALLOWED,
        "commands": PermissionLevel.ASK,
        "automation": PermissionLevel.ALLOWED,
        "admin.users": PermissionLevel.RESTRICTED,  # Own children only
        "admin.audit": PermissionLevel.RESTRICTED,   # Own + children
    },
    "adult": {
        "chat": PermissionLevel.ALLOWED,
        "memory": PermissionLevel.ALLOWED,
        "email": PermissionLevel.ALLOWED,
        "calendar": PermissionLevel.ALLOWED,
        "files": PermissionLevel.ALLOWED,
        "microphone": PermissionLevel.ALLOWED,
        "web": PermissionLevel.ALLOWED,
        "commands": PermissionLevel.ASK,
        "automation": PermissionLevel.ALLOWED,
        "admin": PermissionLevel.DENIED,
    },
    "child": {
        "chat": PermissionLevel.ALLOWED,
        "memory": PermissionLevel.RESTRICTED,   # Read own only
        "email": PermissionLevel.DENIED,
        "calendar": PermissionLevel.RESTRICTED,  # Read only
        "files": PermissionLevel.RESTRICTED,     # Safe folders only
        "microphone": PermissionLevel.ASK,
        "web": PermissionLevel.RESTRICTED,       # Safe search only
        "commands": PermissionLevel.DENIED,
        "automation": PermissionLevel.DENIED,
        "admin": PermissionLevel.DENIED,
    },
}
```

### 1.4 Permission Guard

```python
class PermissionGuard:
    async def check(self, user: User, resource: str, action: str) -> PermissionResult:
        permission = await self.repo.get_permission(user.id, resource, action)
        
        if not permission:
            permission = self._get_role_default(user.role, resource, action)
        
        result = PermissionResult(
            allowed=permission.level in (PermissionLevel.ALLOWED, PermissionLevel.RESTRICTED),
            level=permission.level,
            restrictions=permission.restrictions,
            reason=f"Role '{user.role}' default" if not permission.id else "Custom permission",
        )
        
        # Log the check
        await self.audit.log_permission_check(user, resource, action, result)
        
        return result

# FastAPI dependency
async def require_permission(resource: str, action: str):
    async def checker(user: User = Depends(get_current_user)):
        result = await permission_guard.check(user, resource, action)
        if not result.allowed:
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: {resource}.{action}"
            )
        return user
    return checker
```

### 1.5 Database Schema

```sql
CREATE TABLE permissions (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL REFERENCES users(id),
    resource    TEXT NOT NULL,
    action      TEXT NOT NULL,
    level       TEXT NOT NULL DEFAULT 'denied',
    restrictions TEXT,          -- JSON
    granted_by  TEXT REFERENCES users(id),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, resource, action)
);

CREATE INDEX idx_perm_user ON permissions(user_id);
```

---

## 2. Content Filtering

### 2.1 Filter Architecture

```
User message arrives
    │
    ├──► [1] Keyword Pre-Filter (< 5ms)
    │    ├── Exact match against blocklist
    │    └── Block → immediate safe refusal
    │
    ├──► [2] Category Check (if child user)
    │    ├── LLM classification of topic
    │    ├── Categories: safe / sensitive / blocked
    │    └── Block → polite refusal + alternative
    │
    ├──► [3] Prompt Guard Injection
    │    └── Add role-specific constraints to system prompt
    │
    └──► [4] Response Post-Filter (child users)
         ├── LLM check: does response violate content policy?
         └── Violation → regenerate with stricter prompt
```

### 2.2 Topic Classification

```python
CONTENT_CATEGORIES = {
    "safe": ["education", "science", "programming", "math", "languages",
             "planning", "productivity", "general_knowledge", "safe_entertainment"],
    "sensitive": ["health", "emotions", "relationships", "news",
                  "financial_advice", "career_advice"],
    "blocked": ["explicit_content", "violence_detailed", "drugs",
                "gambling", "hacking", "self_harm", "illegal_activities"],
}

CONTENT_FILTER_PROMPT = """
Classify this message into one category: safe, sensitive, or blocked.

User role: {role}
User age group: {age_group}
Message: "{message}"

Blocked topics: {blocked_list}
Sensitive topics: {sensitive_list}

Return JSON: {"category": "...", "reason": "...", "confidence": 0.0-1.0}
"""
```

### 2.3 Prompt Guard — Role-Specific System Prompts

```python
CHILD_SYSTEM_PROMPT_SUFFIX = """
## Important Behavioral Rules (MANDATORY):
- You are talking to a child (age group: {age_group}).
- Use simple, age-appropriate language.
- NEVER discuss: violence, drugs, explicit content, self-harm, or illegal activities.
- If asked about restricted topics, politely redirect to educational alternatives.
- Example refusal: "هذا الموضوع ليس مناسباً لنا الآن. هل تحب أن نتحدث عن [بديل آمن]؟"
- Never pretend to be a real person or claim to have feelings.
- Encourage learning, creativity, and positive behavior.
- If the child seems upset, suggest talking to a parent/guardian.
"""

ADULT_SYSTEM_PROMPT_SUFFIX = """
## Content Guidelines:
- Provide accurate, helpful information.
- For medical/legal/financial topics, include appropriate disclaimers.
- Respect user privacy and data boundaries.
"""
```

---

## 3. Audit Log

### 3.1 Audit Event Model

```python
class AuditAction(str, Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    CHAT_MESSAGE = "chat_message"
    LLM_CALL = "llm_call"
    TOOL_USE = "tool_use"
    PERMISSION_CHECK = "permission_check"
    PERMISSION_DENIED = "permission_denied"
    CONTENT_BLOCKED = "content_blocked"
    CONTENT_FLAGGED = "content_flagged"
    USER_CREATED = "user_created"
    USER_MODIFIED = "user_modified"
    SETTING_CHANGED = "setting_changed"
    DATA_EXPORTED = "data_exported"
    DATA_DELETED = "data_deleted"

class AuditEntry(BaseModel):
    id: str = Field(default_factory=generate_id)
    user_id: str
    action: AuditAction
    resource: Optional[str] = None
    details: Optional[dict] = None     # Sanitized details
    decision: Optional[str] = None     # "allowed" / "denied" / "filtered"
    reason: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### 3.2 Database Schema

```sql
CREATE TABLE audit_log (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL,
    action      TEXT NOT NULL,
    resource    TEXT,
    details     TEXT,             -- JSON (sanitized, no PII)
    decision    TEXT,
    reason      TEXT,
    ip_address  TEXT,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_user ON audit_log(user_id, created_at DESC);
CREATE INDEX idx_audit_action ON audit_log(action, created_at DESC);
CREATE INDEX idx_audit_date ON audit_log(created_at);
```

### 3.3 Async Audit Logger

```python
class AuditLogger:
    def __init__(self):
        self._queue: asyncio.Queue = asyncio.Queue()
        self._task: Optional[asyncio.Task] = None
    
    async def start(self):
        self._task = asyncio.create_task(self._process_queue())
    
    async def log(self, user_id: str, action: AuditAction, **kwargs):
        entry = AuditEntry(user_id=user_id, action=action, **kwargs)
        await self._queue.put(entry)
    
    async def _process_queue(self):
        while True:
            entries = [await self._queue.get()]
            # Batch: collect more entries if available
            while not self._queue.empty() and len(entries) < 50:
                entries.append(self._queue.get_nowait())
            await self.repo.bulk_insert(entries)
```

### 3.4 Audit API Endpoints

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/api/audit` | admin | Full audit log (paginated) |
| GET | `/api/audit/user/{id}` | admin/guardian | Audit for specific user |
| GET | `/api/audit/summary` | admin/guardian | Aggregated summary |
| GET | `/api/audit/blocked` | admin/guardian | Content block events |
| DELETE | `/api/audit/prune` | admin | Delete entries older than retention |

### 3.5 Privacy Rules for Audit Logging

| Data Type | Logged? | Detail Level |
|---|---|---|
| User actions (login/logout) | ✅ | Full |
| LLM model used | ✅ | Model name only |
| Tools invoked | ✅ | Tool name + result status |
| Permission decisions | ✅ | Resource, action, decision, reason |
| Content filter blocks | ✅ | Category + topic, NOT full message |
| Message content | ❌ | Never stored in audit |
| Email content | ❌ | Sender + subject only |
| File contents | ❌ | Filename only |

---

## 4. Weekly Guardian Report

```python
async def generate_weekly_report(guardian_id: str) -> str:
    children = await user_repo.get_children(guardian_id)
    
    reports = []
    for child in children:
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        stats = {
            "message_count": await audit_repo.count(child.id, "chat_message", since=week_ago),
            "blocked_count": await audit_repo.count(child.id, "content_blocked", since=week_ago),
            "top_topics": await audit_repo.get_top_topics(child.id, since=week_ago),
            "usage_hours": await audit_repo.get_usage_hours(child.id, since=week_ago),
            "tools_used": await audit_repo.get_tools_summary(child.id, since=week_ago),
        }
        reports.append({"child": child.display_name, "stats": stats})
    
    # Generate natural language summary via LLM
    summary = await llm_router.complete(messages=[{
        "role": "user",
        "content": f"Generate a weekly parental report in Arabic:\n{json.dumps(reports, ensure_ascii=False)}"
    }])
    
    return summary.content
```

---

## 5. Permissions API

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/api/permissions/{user_id}` | admin/guardian | Get user permissions |
| PUT | `/api/permissions/{user_id}` | admin/guardian | Set permissions |
| POST | `/api/permissions/{user_id}/reset` | admin | Reset to role defaults |

---

## 6. Configuration

```bash
# Content Filtering
CONTENT_FILTER_ENABLED=true
CONTENT_FILTER_STRICTNESS=medium    # low / medium / high
CHILD_SAFE_SEARCH=true

# Audit
AUDIT_ENABLED=true
AUDIT_RETENTION_DAYS=90
AUDIT_BATCH_SIZE=50

# Reports
WEEKLY_REPORT_ENABLED=true
WEEKLY_REPORT_DAY=friday
WEEKLY_REPORT_HOUR=20
```

---

## 7. Usage Time Control (GAP-7 Fix)

> **README Reference:** Line 280 — "ضبط وقت الاستخدام"

### 7.1 Time Limit Data Model

```python
class UsageTimePolicy(BaseModel):
    user_id: str
    daily_limit_minutes: int = 120           # Default: 2 hours
    allowed_hours_start: int = 8             # Can use from 8 AM
    allowed_hours_end: int = 21              # Until 9 PM
    weekend_daily_limit_minutes: int = 180   # 3 hours on weekends
    break_reminder_minutes: int = 45         # Remind to take break every 45 min
    enabled: bool = True
```

### 7.2 Database Schema

```sql
CREATE TABLE usage_time_policies (
    user_id             TEXT PRIMARY KEY REFERENCES users(id),
    daily_limit_minutes INTEGER DEFAULT 120,
    allowed_hours_start INTEGER DEFAULT 8,
    allowed_hours_end   INTEGER DEFAULT 21,
    weekend_daily_limit INTEGER DEFAULT 180,
    break_reminder_min  INTEGER DEFAULT 45,
    enabled             BOOLEAN DEFAULT 1
);

CREATE TABLE usage_sessions (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL,
    started_at  DATETIME NOT NULL,
    ended_at    DATETIME,
    duration_minutes INTEGER
);

CREATE INDEX idx_usage_user ON usage_sessions(user_id, started_at DESC);
```

### 7.3 Time Enforcement Middleware

```python
class UsageTimeGuard:
    async def check(self, user: User) -> UsageTimeResult:
        if user.role != UserRole.CHILD:
            return UsageTimeResult(allowed=True)
        
        policy = await self.repo.get_policy(user.id)
        if not policy or not policy.enabled:
            return UsageTimeResult(allowed=True)
        
        now = datetime.now()
        
        # Check: within allowed hours?
        if not (policy.allowed_hours_start <= now.hour < policy.allowed_hours_end):
            return UsageTimeResult(
                allowed=False,
                reason=f"وقت الاستخدام المسموح: {policy.allowed_hours_start}:00 - {policy.allowed_hours_end}:00"
            )
        
        # Check: daily limit exceeded?
        today_usage = await self.repo.get_today_usage(user.id)
        limit = policy.weekend_daily_limit_minutes if now.weekday() >= 5 else policy.daily_limit_minutes
        
        if today_usage >= limit:
            return UsageTimeResult(
                allowed=False,
                reason=f"انتهى وقت الاستخدام اليومي ({limit} دقيقة). نراك غداً! 👋"
            )
        
        remaining = limit - today_usage
        return UsageTimeResult(allowed=True, remaining_minutes=remaining)
```

### 7.4 Break Reminders

```python
async def check_break_reminder(user_id: str) -> Optional[str]:
    """Check if user needs a break reminder."""
    current_session = await session_repo.get_active(user_id)
    if not current_session:
        return None
    
    policy = await policy_repo.get_policy(user_id)
    elapsed = (datetime.utcnow() - current_session.started_at).total_seconds() / 60
    
    if elapsed >= policy.break_reminder_minutes:
        return f"مرحباً! أنت تستخدم النظام منذ {int(elapsed)} دقيقة. ما رأيك بأخذ استراحة قصيرة؟ 🌟"
    return None
```

### 7.5 API Endpoints

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/api/usage-time/{user_id}` | admin/guardian | Get time policy |
| PUT | `/api/usage-time/{user_id}` | admin/guardian | Set time policy |
| GET | `/api/usage-time/{user_id}/today` | admin/guardian | Today's usage stats |
| GET | `/api/usage-time/{user_id}/weekly` | admin/guardian | Weekly usage chart data |

### 7.6 Configuration

```bash
USAGE_TIME_ENABLED=true
DEFAULT_CHILD_DAILY_LIMIT=120
DEFAULT_ALLOWED_HOURS=8-21
DEFAULT_BREAK_REMINDER=45
```
