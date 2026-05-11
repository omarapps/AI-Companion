# Database Schema Specification — Phase 2

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-08

---

## 1. Schema Overview

```mermaid
erDiagram
    MESSAGES {
        string id PK
        string conversation_id FK
        string role
        text content
        string model
        string provider
        int token_count
        datetime created_at
    }
    
    CONVERSATIONS {
        string id PK
        string title
        string summary
        datetime created_at
        datetime updated_at
        bool is_active
    }
    
    USER_FACTS {
        string id PK
        string category
        string key
        text value
        float confidence
        string source_message_id FK
        bool is_active
        datetime learned_at
        datetime updated_at
        datetime expires_at
    }
    
    PREFERENCES {
        string id PK
        string domain
        string key
        text value
        string source_message_id FK
        datetime created_at
        datetime updated_at
    }
    
    TASKS {
        string id PK
        string title
        text description
        string status
        string priority
        string source_message_id FK
        datetime due_date
        datetime created_at
        datetime completed_at
    }
    
    EVENTS {
        string id PK
        string title
        text description
        datetime start_time
        datetime end_time
        string recurrence
        string source_message_id FK
        bool reminder_sent
        datetime created_at
    }

    CONVERSATIONS ||--o{ MESSAGES : contains
    MESSAGES ||--o{ USER_FACTS : extracted_from
    MESSAGES ||--o{ PREFERENCES : extracted_from
    MESSAGES ||--o{ TASKS : extracted_from
    MESSAGES ||--o{ EVENTS : extracted_from
```

---

## 2. Table Definitions

### 2.1 `conversations`

Represents a logical conversation thread. Phase 2 uses a single continuous conversation by default.

```sql
CREATE TABLE conversations (
    id              TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id         TEXT NOT NULL DEFAULT 'default_user',
    title           TEXT,
    summary         TEXT,
    message_count   INTEGER DEFAULT 0,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active       BOOLEAN DEFAULT 1
);

CREATE INDEX idx_conversations_user ON conversations(user_id);
CREATE INDEX idx_conversations_active ON conversations(is_active);
```

### 2.2 `messages`

Every message ever exchanged, stored permanently.

```sql
CREATE TABLE messages (
    id              TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    conversation_id TEXT NOT NULL REFERENCES conversations(id),
    user_id         TEXT NOT NULL DEFAULT 'default_user',
    role            TEXT NOT NULL CHECK(role IN ('system', 'user', 'assistant')),
    content         TEXT NOT NULL,
    model           TEXT,
    provider        TEXT,
    token_count     INTEGER,
    metadata        TEXT,           -- JSON: extra data (e.g., attached files)
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_messages_conversation ON messages(conversation_id, created_at);
CREATE INDEX idx_messages_user ON messages(user_id);
CREATE INDEX idx_messages_created ON messages(created_at DESC);
```

### 2.3 `user_facts`

Structured knowledge extracted from conversations about the user.

```sql
CREATE TABLE user_facts (
    id                  TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id             TEXT NOT NULL DEFAULT 'default_user',
    category            TEXT NOT NULL,
    key                 TEXT NOT NULL,
    value               TEXT NOT NULL,
    confidence          REAL DEFAULT 0.8 CHECK(confidence >= 0 AND confidence <= 1),
    source_message_id   TEXT REFERENCES messages(id),
    source_summary      TEXT,          -- Human-readable: "Learned from conversation on May 8"
    is_active           BOOLEAN DEFAULT 1,
    learned_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at          DATETIME       -- NULL = permanent
);

CREATE INDEX idx_facts_user ON user_facts(user_id, is_active);
CREATE INDEX idx_facts_category ON user_facts(category, is_active);
CREATE UNIQUE INDEX idx_facts_unique ON user_facts(user_id, category, key) 
    WHERE is_active = 1;
```

**Fact Categories:**

| Category | Example Keys | Example Values |
|---|---|---|
| `personal` | name, age, location, occupation | "أحمد", "32", "القاهرة", "مهندس برمجيات" |
| `family` | wife_name, children_count, brother | "سارة", "2", "محمد" |
| `work` | company, role, team, project | "شركة X", "مطور أول", "فريق الباكند" |
| `education` | degree, university, major | "بكالوريوس", "جامعة القاهرة", "هندسة حاسبات" |
| `preference` | language, communication_style | "العربية", "رسمي مختصر" |
| `interest` | hobby, sport, music | "البرمجة", "كرة القدم", "موسيقى كلاسيكية" |
| `health` | allergy, condition | "حساسية القمح", "ضغط منخفض" |
| `technical` | os, editor, languages | "Windows 11", "VS Code", "Python, TypeScript" |
| `context` | current_project, current_focus | "مشروع المساعد الشخصي", "بناء المرحلة 2" |

### 2.4 `preferences`

User preferences for system behavior and interaction style.

```sql
CREATE TABLE preferences (
    id                  TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id             TEXT NOT NULL DEFAULT 'default_user',
    domain              TEXT NOT NULL,   -- 'chat', 'notification', 'display', etc.
    key                 TEXT NOT NULL,
    value               TEXT NOT NULL,
    source_message_id   TEXT REFERENCES messages(id),
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_prefs_unique ON preferences(user_id, domain, key);
```

### 2.5 `tasks`

Tasks and commitments mentioned in conversation.

```sql
CREATE TABLE tasks (
    id                  TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id             TEXT NOT NULL DEFAULT 'default_user',
    title               TEXT NOT NULL,
    description         TEXT,
    status              TEXT DEFAULT 'open' 
                        CHECK(status IN ('open', 'in_progress', 'done', 'cancelled', 'deferred')),
    priority            TEXT DEFAULT 'medium'
                        CHECK(priority IN ('low', 'medium', 'high', 'urgent')),
    source_message_id   TEXT REFERENCES messages(id),
    due_date            DATETIME,
    reminder_at         DATETIME,
    tags                TEXT,           -- JSON array
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    completed_at        DATETIME,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_tasks_user_status ON tasks(user_id, status);
CREATE INDEX idx_tasks_due ON tasks(due_date) WHERE status = 'open';
```

### 2.6 `events`

Calendar events and appointments.

```sql
CREATE TABLE events (
    id                  TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    user_id             TEXT NOT NULL DEFAULT 'default_user',
    title               TEXT NOT NULL,
    description         TEXT,
    start_time          DATETIME NOT NULL,
    end_time            DATETIME,
    is_all_day          BOOLEAN DEFAULT 0,
    location            TEXT,
    recurrence          TEXT,           -- JSON: rrule-style
    source_message_id   TEXT REFERENCES messages(id),
    external_id         TEXT,           -- For Phase 4 calendar sync
    reminder_sent       BOOLEAN DEFAULT 0,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_events_user_time ON events(user_id, start_time);
CREATE INDEX idx_events_upcoming ON events(start_time) 
    WHERE start_time > CURRENT_TIMESTAMP;
```

### 2.7 `extraction_log`

Audit trail of what the extraction engine produced.

```sql
CREATE TABLE extraction_log (
    id                  TEXT PRIMARY KEY DEFAULT (lower(hex(randomblob(16)))),
    source_message_id   TEXT NOT NULL REFERENCES messages(id),
    extraction_type     TEXT NOT NULL,  -- 'fact', 'task', 'event', 'preference'
    extracted_data      TEXT NOT NULL,  -- JSON of extracted items
    model_used          TEXT,
    tokens_used         INTEGER,
    duration_ms         INTEGER,
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_extraction_message ON extraction_log(source_message_id);
```

---

## 3. SQLAlchemy ORM Models

```python
from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, Integer, ForeignKey
from sqlalchemy.orm import DeclarativeBase, relationship
from datetime import datetime
import uuid

class Base(DeclarativeBase):
    pass

def generate_id():
    return str(uuid.uuid4())

class Conversation(Base):
    __tablename__ = "conversations"
    
    id = Column(String, primary_key=True, default=generate_id)
    user_id = Column(String, nullable=False, default="default_user")
    title = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    message_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    messages = relationship("Message", back_populates="conversation")

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(String, primary_key=True, default=generate_id)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False)
    user_id = Column(String, nullable=False, default="default_user")
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    model = Column(String, nullable=True)
    provider = Column(String, nullable=True)
    token_count = Column(Integer, nullable=True)
    metadata_ = Column("metadata", Text, nullable=True)  # JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    
    conversation = relationship("Conversation", back_populates="messages")

class UserFact(Base):
    __tablename__ = "user_facts"
    
    id = Column(String, primary_key=True, default=generate_id)
    user_id = Column(String, nullable=False, default="default_user")
    category = Column(String, nullable=False)
    key = Column(String, nullable=False)
    value = Column(Text, nullable=False)
    confidence = Column(Float, default=0.8)
    source_message_id = Column(String, ForeignKey("messages.id"))
    source_summary = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    learned_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(String, primary_key=True, default=generate_id)
    user_id = Column(String, nullable=False, default="default_user")
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String, default="open")
    priority = Column(String, default="medium")
    source_message_id = Column(String, ForeignKey("messages.id"))
    due_date = Column(DateTime, nullable=True)
    reminder_at = Column(DateTime, nullable=True)
    tags = Column(Text, nullable=True)  # JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Event(Base):
    __tablename__ = "events"
    
    id = Column(String, primary_key=True, default=generate_id)
    user_id = Column(String, nullable=False, default="default_user")
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    is_all_day = Column(Boolean, default=False)
    location = Column(String, nullable=True)
    recurrence = Column(Text, nullable=True)  # JSON
    source_message_id = Column(String, ForeignKey("messages.id"))
    external_id = Column(String, nullable=True)
    reminder_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
```

---

## 4. Migration Strategy

Using Alembic for schema versioning:

```
backend/
├── alembic.ini
├── alembic/
│   ├── env.py
│   ├── versions/
│   │   ├── 001_initial_schema.py
│   │   ├── 002_add_extraction_log.py
│   │   └── ...
│   └── script.py.mako
```

Commands:
```bash
# Create migration
alembic revision --autogenerate -m "add user_facts table"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```
