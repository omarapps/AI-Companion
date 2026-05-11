# Email & Calendar Integration Specification — Phase 4

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09

---

## 1. Email Integration Architecture

```
┌────────────────────────────────────┐
│         EmailService               │
│                                    │
│  ┌──────────────────────────────┐  │
│  │      Provider Router         │  │
│  │  Gmail API? → GmailProvider  │  │
│  │  Other?     → IMAPProvider   │  │
│  └──────────┬───────────────────┘  │
│             │                      │
│  ┌──────────▼──────────┐           │
│  │  Email Processor    │           │
│  │  • Classify         │           │
│  │  • Summarize        │           │
│  │  • Extract entities │           │
│  └──────────┬──────────┘           │
│             │                      │
│  ┌──────────▼──────────┐           │
│  │  Notification       │           │
│  │  Dispatcher         │           │
│  └─────────────────────┘           │
└────────────────────────────────────┘
```

---

## 2. Gmail API Integration

### 2.1 OAuth2 Flow

```
User clicks "Connect Gmail" in Settings
    │
    ├──► Backend generates OAuth2 URL
    │    Scopes: gmail.readonly, gmail.modify
    │
    ├──► User redirected to Google consent screen
    │
    ├──► Google redirects back with auth code
    │
    ├──► Backend exchanges code for tokens
    │    ├── access_token (1 hour)
    │    └── refresh_token (permanent)
    │
    ├──► Tokens encrypted and stored in SQLite
    │
    └──► Email checking job starts automatically
```

### 2.2 OAuth2 Endpoint

```
GET /api/integrations/gmail/auth
→ Redirect to Google consent URL

GET /api/integrations/gmail/callback?code=...
→ Exchange code for tokens, store, return success

GET /api/integrations/gmail/status
→ { "connected": true, "email": "user@gmail.com", "last_sync": "..." }

DELETE /api/integrations/gmail/disconnect
→ Revoke tokens, stop email checking
```

### 2.3 Gmail Provider

```python
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

class GmailProvider:
    def __init__(self, credentials: Credentials):
        self.service = build('gmail', 'v1', credentials=credentials)
    
    async def get_unread_messages(
        self, 
        max_results: int = 20,
        since: datetime = None
    ) -> list[EmailMessage]:
        """Fetch unread messages from inbox."""
        query = "is:unread is:inbox"
        if since:
            query += f" after:{since.strftime('%Y/%m/%d')}"
        
        results = self.service.users().messages().list(
            userId='me',
            q=query,
            maxResults=max_results,
        ).execute()
        
        messages = []
        for msg_ref in results.get('messages', []):
            msg = self.service.users().messages().get(
                userId='me',
                id=msg_ref['id'],
                format='full',
            ).execute()
            messages.append(self._parse_message(msg))
        
        return messages
    
    def _parse_message(self, raw: dict) -> EmailMessage:
        headers = {h['name']: h['value'] for h in raw['payload']['headers']}
        body = self._extract_body(raw['payload'])
        
        return EmailMessage(
            id=raw['id'],
            thread_id=raw['threadId'],
            sender=headers.get('From', ''),
            to=headers.get('To', ''),
            subject=headers.get('Subject', ''),
            body=body,
            date=parse_email_date(headers.get('Date', '')),
            labels=raw.get('labelIds', []),
            snippet=raw.get('snippet', ''),
        )
```

### 2.4 IMAP Fallback

```python
import aioimaplib

class IMAPProvider:
    def __init__(self, host: str, port: int, email: str, password: str):
        self.host = host
        self.port = port
        self.email = email
        self.password = password
    
    async def get_unread_messages(self, max_results: int = 20) -> list[EmailMessage]:
        imap = aioimaplib.IMAP4_SSL(self.host, self.port)
        await imap.wait_hello_from_server()
        await imap.login(self.email, self.password)
        await imap.select('INBOX')
        
        _, data = await imap.search('UNSEEN')
        message_ids = data[0].split()[-max_results:]
        
        messages = []
        for msg_id in message_ids:
            _, msg_data = await imap.fetch(msg_id.decode(), '(RFC822)')
            messages.append(self._parse_raw_email(msg_data))
        
        await imap.logout()
        return messages
```

---

## 3. Email Classification

LLM-based email classification:

```python
CLASSIFICATION_PROMPT = """
Classify this email into one of these categories:
- urgent: Requires immediate action or response
- important: Significant but not time-critical
- normal: Regular correspondence
- newsletter: Automated/marketing/newsletter
- spam: Unwanted or suspicious

Also extract:
- summary: 1-2 sentence summary
- action_required: boolean — does this need a response?
- related_contacts: names of people mentioned
- related_tasks: any action items implied
- deadline: if any deadline is mentioned (ISO 8601)

Email:
From: {sender}
Subject: {subject}
Date: {date}
Body: {body_preview}

Return JSON only.
"""

class EmailClassification(BaseModel):
    category: Literal["urgent", "important", "normal", "newsletter", "spam"]
    summary: str
    action_required: bool
    related_contacts: list[str] = []
    related_tasks: list[str] = []
    deadline: Optional[datetime] = None
    confidence: float
```

---

## 4. Calendar Integration

### 4.1 Natural Language Event Creation

```python
NL_EVENT_PROMPT = """
Parse this natural language text into a calendar event.
Current date/time: {now}
User timezone: {timezone}

Text: "{user_text}"

Return JSON:
{
  "title": "event title",
  "start_time": "ISO 8601 datetime",
  "end_time": "ISO 8601 datetime",
  "location": "location or null",
  "description": "description or null",
  "confidence": 0.0-1.0
}

Examples:
- "اجتماع غداً الساعة 3" → tomorrow at 15:00, duration 1 hour
- "موعد مع أحمد يوم الخميس من 2 إلى 4" → Thursday 14:00-16:00
- "عشاء مع العائلة الجمعة الساعة 8 مساءً في مطعم الحديقة" → Friday 20:00
"""
```

### 4.3 Meeting Reminder Flow

```python
async def check_calendar_reminders():
    """Check for upcoming meetings and send reminders."""
    now = datetime.utcnow()
    
    # Get events in the next 20 minutes
    upcoming = await calendar_service.get_events_between(
        start=now,
        end=now + timedelta(minutes=20)
    )
    
    for event in upcoming:
        minutes_until = (event.start_time - now).total_seconds() / 60
        
        if 14 <= minutes_until <= 16:  # ~15 min reminder
            # Generate meeting prep summary
            prep = await generate_meeting_prep(event)
            
            await dispatcher.dispatch(Notification(
                type=NotificationType.CALENDAR,
                priority=NotificationPriority.HIGH,
                title=f"⏰ {event.title} بعد 15 دقيقة",
                body=prep,
                data={"event_id": event.id, "start_time": event.start_time.isoformat()},
            ))
        
        elif 4 <= minutes_until <= 6:  # ~5 min reminder
            await dispatcher.dispatch(Notification(
                type=NotificationType.CALENDAR,
                priority=NotificationPriority.URGENT,
                title=f"🔔 {event.title} بعد 5 دقائق!",
                body=f"الموقع: {event.location or 'غير محدد'}",
            ))
```

### 4.4 Calendar API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/integrations/calendar/auth` | Start OAuth2 flow |
| GET | `/api/integrations/calendar/callback` | OAuth2 callback |
| GET | `/api/integrations/calendar/status` | Connection status |
| GET | `/api/integrations/calendar/events` | List events (date range) |
| POST | `/api/integrations/calendar/events` | Create event (NL or structured) |
| DELETE | `/api/integrations/calendar/disconnect` | Disconnect |

---

## 5. Email Data Model

```python
class EmailMessage(BaseModel):
    id: str
    thread_id: Optional[str] = None
    provider: Literal["gmail", "imap"]
    sender: str
    sender_name: Optional[str] = None
    to: str
    subject: str
    body: str
    snippet: str                        # First 100 chars
    date: datetime
    is_read: bool = False
    labels: list[str] = []
    classification: Optional[EmailClassification] = None
    attachments: list[dict] = []

class CalendarEvent(BaseModel):
    id: str
    provider: Literal["google", "local"]
    title: str
    description: Optional[str] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    is_all_day: bool = False
    location: Optional[str] = None
    attendees: list[str] = []
    recurrence: Optional[str] = None
    reminder_sent_15: bool = False
    reminder_sent_5: bool = False
```

---

## 6. Email Database Table

```sql
CREATE TABLE email_cache (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL DEFAULT 'default_user',
    provider        TEXT NOT NULL,
    sender          TEXT NOT NULL,
    sender_name     TEXT,
    subject         TEXT NOT NULL,
    snippet         TEXT,
    body_preview    TEXT,               -- First 500 chars (not full body)
    classification  TEXT,               -- JSON
    is_read         BOOLEAN DEFAULT 0,
    date            DATETIME NOT NULL,
    fetched_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_email_user_date ON email_cache(user_id, date DESC);
CREATE INDEX idx_email_unread ON email_cache(user_id, is_read);
```

---

## 7. Security: OAuth Token Storage

```python
class OAuthTokenStore:
    """Encrypted storage for OAuth2 tokens."""
    
    def __init__(self, encryption_key: str):
        self.fernet = Fernet(encryption_key.encode())
    
    async def save_tokens(self, user_id: str, service: str, tokens: dict):
        encrypted = self.fernet.encrypt(json.dumps(tokens).encode())
        await db.execute(
            "INSERT OR REPLACE INTO oauth_tokens (user_id, service, encrypted_tokens, updated_at) "
            "VALUES (?, ?, ?, ?)",
            [user_id, service, encrypted.decode(), datetime.utcnow()]
        )
    
    async def load_tokens(self, user_id: str, service: str) -> Optional[dict]:
        row = await db.fetchone(
            "SELECT encrypted_tokens FROM oauth_tokens WHERE user_id=? AND service=?",
            [user_id, service]
        )
        if row:
            decrypted = self.fernet.decrypt(row['encrypted_tokens'].encode())
            return json.loads(decrypted)
        return None
```

```sql
CREATE TABLE oauth_tokens (
    user_id     TEXT NOT NULL,
    service     TEXT NOT NULL,            -- 'gmail', 'calendar'
    encrypted_tokens TEXT NOT NULL,
    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, service)
);
```

---

## 8. Configuration

```bash
# Email
GMAIL_CLIENT_ID=...
GMAIL_CLIENT_SECRET=...
GMAIL_REDIRECT_URI=http://localhost:8000/api/integrations/gmail/callback
EMAIL_CHECK_INTERVAL_MINUTES=10
EMAIL_MAX_FETCH=20

# IMAP (non-Gmail)
IMAP_HOST=
IMAP_PORT=993
IMAP_EMAIL=
IMAP_PASSWORD=

# Calendar
GCAL_CLIENT_ID=...
GCAL_CLIENT_SECRET=...
GCAL_REDIRECT_URI=http://localhost:8000/api/integrations/calendar/callback
CALENDAR_TIMEZONE=Africa/Cairo

# OAuth encryption
OAUTH_ENCRYPTION_KEY=...    # Fernet key for token encryption
```

---

## 9. Email Reply Suggestions & Draft Preparation (GAP-2 Fix)

> **README Reference:** Lines 111–112 — "اقتراح ردود" and "تجهيز مسودات للرد"  
> **Note:** Phase 4 is read-only for email. Reply/draft features are planned for Phase 4.5 (post-MVP).

### 9.1 Reply Suggestion Flow

```
User views classified email
    │
    ├──► [1] User clicks "اقترح رد" (Suggest Reply)
    │
    ├──► [2] Build context:
    │    ├── Email subject, sender, body
    │    ├── Conversation history with this sender (from memory)
    │    ├── Related tasks or events
    │    └── User's communication style preferences
    │
    ├──► [3] LLM generates 2–3 reply options
    │    ├── Short acknowledgment ("شكراً، استلمت الرسالة")
    │    ├── Detailed response (answers questions in email)
    │    └── Deferral ("سأعود إليك لاحقاً بخصوص...")
    │
    ├──► [4] User selects and edits a reply
    │
    └──► [5] Draft saved locally (NOT sent automatically)
         └── Future: send via Gmail API with explicit user confirmation
```

### 9.2 Draft Preparation

```python
class EmailDraftService:
    async def suggest_replies(self, email: EmailMessage, user_id: str) -> list[DraftReply]:
        # Gather context
        sender_facts = await memory_service.search(email.sender, user_id)
        related_tasks = await task_repo.search(email.subject, user_id)
        
        prompt = f"""
Generate 3 reply options for this email in the same language.
Sender: {email.sender}
Subject: {email.subject}
Body: {email.body[:2000]}
Context about sender: {json.dumps(sender_facts, ensure_ascii=False)}
Related tasks: {json.dumps(related_tasks, ensure_ascii=False)}

Return JSON array: [
  {{"type": "acknowledge", "body": "..."}},
  {{"type": "detailed", "body": "..."}},
  {{"type": "defer", "body": "..."}}
]
"""
        result = await llm_router.complete(messages=[{"role": "user", "content": prompt}])
        return [DraftReply(**r) for r in json.loads(result.content)]

class DraftReply(BaseModel):
    type: Literal["acknowledge", "detailed", "defer"]
    body: str
    subject: Optional[str] = None
```

### 9.3 Draft Storage

```sql
CREATE TABLE email_drafts (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL,
    email_id    TEXT NOT NULL,          -- Original email being replied to
    reply_type  TEXT NOT NULL,
    subject     TEXT,
    body        TEXT NOT NULL,
    status      TEXT DEFAULT 'draft',   -- draft / sent / discarded
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME
);
```

### 9.4 API Endpoints (Reply/Draft)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/email/{id}/suggest-replies` | Generate reply suggestions |
| POST | `/api/email/drafts` | Save a draft |
| GET | `/api/email/drafts` | List user drafts |
| DELETE | `/api/email/drafts/{id}` | Discard a draft |

---

## 10. Email ↔ Memory Cross-Linking (GAP-3 Fix)

> **README Reference:** Line 115 — "ربط الإيميل بمواعيد أو مهام أو أشخاص"

### 10.1 Cross-Linking Model

```python
class EmailLink(BaseModel):
    id: str = Field(default_factory=generate_id)
    email_id: str                    # Source email
    linked_type: Literal["task", "event", "contact", "memory"]
    linked_id: str                   # ID of linked entity
    relationship: str                # e.g., "mentioned_in", "created_from", "related_to"
    confidence: float = 0.8
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### 10.2 Auto-Linking Pipeline

```python
async def auto_link_email(email: EmailMessage, user_id: str):
    """Run after email classification to create cross-links."""
    
    # Link to contacts: match sender against known people in memory
    contact_facts = await memory_service.search(
        f"person named {email.sender_name}", user_id, limit=3
    )
    for fact in contact_facts:
        await link_repo.create(EmailLink(
            email_id=email.id, linked_type="contact",
            linked_id=fact.id, relationship="from_contact"
        ))
    
    # Link to tasks: check if email mentions known tasks
    open_tasks = await task_repo.get_open(user_id)
    for task in open_tasks:
        if task.title.lower() in email.body.lower():
            await link_repo.create(EmailLink(
                email_id=email.id, linked_type="task",
                linked_id=task.id, relationship="related_to"
            ))
    
    # Link to events: check if email mentions upcoming events
    upcoming = await event_repo.get_upcoming(user_id, days=7)
    for event in upcoming:
        if event.title.lower() in email.body.lower():
            await link_repo.create(EmailLink(
                email_id=email.id, linked_type="event",
                linked_id=event.id, relationship="mentions_event"
            ))
```

### 10.3 Database Schema

```sql
CREATE TABLE email_links (
    id          TEXT PRIMARY KEY,
    email_id    TEXT NOT NULL,
    linked_type TEXT NOT NULL,
    linked_id   TEXT NOT NULL,
    relationship TEXT NOT NULL,
    confidence  REAL DEFAULT 0.8,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_email_links ON email_links(email_id);
CREATE INDEX idx_linked_entity ON email_links(linked_type, linked_id);
```
