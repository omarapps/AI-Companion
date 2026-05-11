# RFC-018: Rules Engine & File Watching

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 4

---

## Summary

This RFC defines the natural language rules engine that lets users create automation rules ("if X happens, do Y") and the file watching system that monitors directories for changes.

---

## Motivation

Power users want customizable automation:
- "إذا وصل إيميل من المدير، نبهني فوراً"
- "قبل أي اجتماع بساعة، لخص لي آخر محادثاتنا عن الموضوع"
- "إذا تغير ملف في مجلد المشروع، أخبرني"

These are personal automation rules that give the user fine-grained control over the companion's proactive behavior.

---

## Design

### Rule Structure

```python
class AutomationRule(BaseModel):
    id: str = Field(default_factory=generate_id)
    user_id: str = "default_user"
    name: str                              # Human-readable name
    natural_language: str                  # Original user text
    trigger: RuleTrigger                   # When to fire
    conditions: list[RuleCondition] = []   # Additional filters
    actions: list[RuleAction]              # What to do
    is_active: bool = True
    fire_count: int = 0                    # How many times triggered
    last_fired: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)

class RuleTrigger(BaseModel):
    type: Literal["email_received", "calendar_event_soon", "task_overdue",
                   "file_changed", "time_cron", "keyword_mentioned"]
    config: dict                           # Trigger-specific params

class RuleCondition(BaseModel):
    field: str                             # e.g., "sender", "subject"
    operator: Literal["equals", "contains", "matches", "gt", "lt"]
    value: str

class RuleAction(BaseModel):
    type: Literal["notify", "summarize", "inject_chat", "run_extraction"]
    config: dict                           # Action-specific params
```

### Natural Language → Rule Parsing

```python
RULE_PARSING_PROMPT = """
Parse this automation rule into structured JSON.

User rule: "{user_text}"

Return:
{
  "name": "short descriptive name",
  "trigger": {
    "type": "email_received|calendar_event_soon|task_overdue|file_changed|time_cron|keyword_mentioned",
    "config": { ... trigger-specific params ... }
  },
  "conditions": [
    { "field": "...", "operator": "equals|contains|matches", "value": "..." }
  ],
  "actions": [
    { "type": "notify|summarize|inject_chat", "config": { ... } }
  ],
  "confidence": 0.0-1.0
}

Examples:
1. "إذا وصل إيميل من أحمد نبهني فوراً"
   → trigger: email_received, condition: sender contains "أحمد", action: notify(priority=urgent)

2. "قبل أي اجتماع بساعة لخص لي آخر محادثاتنا"
   → trigger: calendar_event_soon(minutes=60), action: summarize(context=related_memories)

3. "كل صباح الساعة 8 أرسل لي ملخص المهام"
   → trigger: time_cron(hour=8), action: summarize(source=tasks)
"""
```

### Rule Evaluation Engine

```python
class RuleEngine:
    """Evaluates rules against incoming events."""
    
    async def evaluate(self, event_type: str, event_data: dict):
        """Check all active rules against an event."""
        rules = await self.repo.get_active_rules_by_trigger(event_type)
        
        for rule in rules:
            if self._check_conditions(rule.conditions, event_data):
                await self._execute_actions(rule, event_data)
                
                # Update stats
                rule.fire_count += 1
                rule.last_fired = datetime.utcnow()
                await self.repo.update_rule(rule)
    
    def _check_conditions(self, conditions: list[RuleCondition], data: dict) -> bool:
        for cond in conditions:
            value = data.get(cond.field, "")
            if cond.operator == "equals" and str(value) != cond.value:
                return False
            elif cond.operator == "contains" and cond.value not in str(value):
                return False
            elif cond.operator == "matches":
                if not re.search(cond.value, str(value), re.IGNORECASE):
                    return False
        return True
    
    async def _execute_actions(self, rule: AutomationRule, data: dict):
        for action in rule.actions:
            if action.type == "notify":
                await self._action_notify(action.config, data, rule)
            elif action.type == "summarize":
                await self._action_summarize(action.config, data, rule)
            elif action.type == "inject_chat":
                await self._action_inject_chat(action.config, data, rule)
```

### Integration with Event Bus

```python
# In scheduler setup:
event_bus.on("email.new", rule_engine.evaluate_email_rules)
event_bus.on("calendar.upcoming", rule_engine.evaluate_calendar_rules)
event_bus.on("task.overdue", rule_engine.evaluate_task_rules)
event_bus.on("file.changed", rule_engine.evaluate_file_rules)
```

---

## File Watching

### Watchdog Integration

```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class FileWatchService:
    def __init__(self, event_bus: EventBus):
        self.observer = Observer()
        self.event_bus = event_bus
        self.watches: dict[str, any] = {}
    
    def add_watch(self, path: str, recursive: bool = False):
        handler = CompanionFileHandler(self.event_bus, path)
        watch = self.observer.schedule(handler, path, recursive=recursive)
        self.watches[path] = watch
    
    def remove_watch(self, path: str):
        if path in self.watches:
            self.observer.unschedule(self.watches[path])
            del self.watches[path]
    
    def start(self):
        self.observer.start()
    
    def stop(self):
        self.observer.stop()
        self.observer.join()

class CompanionFileHandler(FileSystemEventHandler):
    def __init__(self, event_bus: EventBus, watch_path: str):
        self.event_bus = event_bus
        self.watch_path = watch_path
        self._debounce: dict[str, float] = {}
    
    def on_modified(self, event):
        if event.is_directory:
            return
        self._emit_debounced("file.modified", event.src_path)
    
    def on_created(self, event):
        if event.is_directory:
            return
        self._emit_debounced("file.created", event.src_path)
    
    def on_deleted(self, event):
        if event.is_directory:
            return
        asyncio.run_coroutine_threadsafe(
            self.event_bus.emit("file.deleted", {
                "path": event.src_path,
                "watch_path": self.watch_path,
            }),
            asyncio.get_event_loop()
        )
    
    def _emit_debounced(self, event_type: str, path: str):
        """Debounce rapid file events (editors save multiple times)."""
        now = time.time()
        last = self._debounce.get(path, 0)
        if now - last < 2.0:  # 2 second debounce
            return
        self._debounce[path] = now
        asyncio.run_coroutine_threadsafe(
            self.event_bus.emit(event_type, {
                "path": path,
                "watch_path": self.watch_path,
                "filename": Path(path).name,
            }),
            asyncio.get_event_loop()
        )
```

### File Watch API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/automation/watches` | List watched directories |
| POST | `/api/automation/watches` | Add a directory watch |
| DELETE | `/api/automation/watches/{id}` | Remove a watch |

---

## Rules API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/automation/rules` | List all rules |
| POST | `/api/automation/rules` | Create rule (NL or structured) |
| PATCH | `/api/automation/rules/{id}` | Update rule |
| DELETE | `/api/automation/rules/{id}` | Delete rule |
| POST | `/api/automation/rules/{id}/toggle` | Enable/disable |
| GET | `/api/automation/rules/{id}/history` | Execution history |

---

## Rules Database Schema

```sql
CREATE TABLE automation_rules (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL DEFAULT 'default_user',
    name            TEXT NOT NULL,
    natural_language TEXT NOT NULL,
    trigger_type    TEXT NOT NULL,
    trigger_config  TEXT NOT NULL,         -- JSON
    conditions      TEXT DEFAULT '[]',     -- JSON array
    actions         TEXT NOT NULL,         -- JSON array
    is_active       BOOLEAN DEFAULT 1,
    fire_count      INTEGER DEFAULT 0,
    last_fired      DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE rule_execution_log (
    id              TEXT PRIMARY KEY,
    rule_id         TEXT NOT NULL REFERENCES automation_rules(id),
    event_type      TEXT NOT NULL,
    event_data      TEXT,                 -- JSON
    actions_executed TEXT,                -- JSON
    success         BOOLEAN DEFAULT 1,
    error           TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE file_watches (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL DEFAULT 'default_user',
    path            TEXT NOT NULL,
    recursive       BOOLEAN DEFAULT 0,
    is_active       BOOLEAN DEFAULT 1,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_rules_active ON automation_rules(user_id, is_active);
CREATE INDEX idx_watches_active ON file_watches(user_id, is_active);
```

---

## Decision

Build a **natural language rules engine** that parses user rules via LLM into structured trigger-condition-action triples. Integrate with the Event Bus to evaluate rules against incoming events (email, calendar, task, file). Use **watchdog** for file system monitoring with 2-second debounce. Store rules and execution history in SQLite. All rule evaluations are logged for transparency.
