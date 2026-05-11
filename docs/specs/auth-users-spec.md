# Authentication & User Management Specification — Phase 5

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09

---

## 1. User Data Model

```python
class UserRole(str, Enum):
    ADMIN = "admin"
    GUARDIAN = "guardian"
    ADULT = "adult"
    CHILD = "child"

class UserStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    LOCKED = "locked"

class User(BaseModel):
    id: str = Field(default_factory=generate_id)
    username: str
    display_name: str
    role: UserRole
    status: UserStatus = UserStatus.ACTIVE
    age_group: Optional[Literal["child_6_9", "child_10_12", "teen_13_15", "teen_16_17", "adult"]] = None
    guardian_id: Optional[str] = None
    avatar: Optional[str] = None
    language: str = "ar"
    timezone: str = "Africa/Cairo"
    password_hash: str
    last_login: Optional[datetime] = None
    failed_login_count: int = 0
    locked_until: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class UserSession(BaseModel):
    id: str = Field(default_factory=generate_id)
    user_id: str
    token: str
    device_info: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime
    is_revoked: bool = False
```

---

## 2. Database Schema

```sql
CREATE TABLE users (
    id              TEXT PRIMARY KEY,
    username        TEXT NOT NULL UNIQUE,
    display_name    TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'adult',
    status          TEXT NOT NULL DEFAULT 'active',
    age_group       TEXT,
    guardian_id     TEXT REFERENCES users(id),
    avatar          TEXT,
    language        TEXT DEFAULT 'ar',
    timezone        TEXT DEFAULT 'Africa/Cairo',
    password_hash   TEXT NOT NULL,
    last_login      DATETIME,
    failed_login_count INTEGER DEFAULT 0,
    locked_until    DATETIME,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_guardian ON users(guardian_id);

CREATE TABLE sessions (
    id              TEXT PRIMARY KEY,
    user_id         TEXT NOT NULL REFERENCES users(id),
    token           TEXT NOT NULL UNIQUE,
    device_info     TEXT,
    ip_address      TEXT,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at      DATETIME NOT NULL,
    is_revoked      BOOLEAN DEFAULT 0
);

CREATE INDEX idx_sessions_token ON sessions(token);
CREATE INDEX idx_sessions_user ON sessions(user_id, is_revoked);
```

---

## 3. Authentication Flow

### 3.1 Login

```
User submits username + password
    │
    ├──► Check user exists → No → "invalid credentials"
    ├──► Check account locked → Locked → show lock timer
    ├──► Check account suspended → "contact admin"
    ├──► Verify bcrypt hash
    │    ├── Wrong → increment failed count → if >=5: lock 15min
    │    └── Correct → reset failed count
    ├──► Generate session token (secrets.token_urlsafe(32))
    ├──► Set expiry (admin/adult: 24h, child: 4h)
    ├──► Store session, set HTTP-only cookie
    └──► Return user profile
```

### 3.2 Session Middleware

```python
async def get_current_user(request: Request) -> User:
    token = request.cookies.get("session_token")
    if not token:
        raise HTTPException(status_code=401)
    
    session = await session_repo.get_by_token(token)
    if not session or session.is_revoked or session.expires_at < datetime.utcnow():
        raise HTTPException(status_code=401)
    
    user = await user_repo.get_by_id(session.user_id)
    if not user or user.status != UserStatus.ACTIVE:
        raise HTTPException(status_code=401)
    
    request.state.user = user
    return user
```

### 3.3 First-Run Setup

On first launch (no users in DB), show setup wizard to create the initial admin account.

---

## 4. API Endpoints

### Authentication

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/login` | ❌ | Login |
| POST | `/api/auth/logout` | ✅ | Revoke session |
| POST | `/api/auth/logout-all` | ✅ | Revoke all sessions |
| GET | `/api/auth/me` | ✅ | Current user profile |
| POST | `/api/auth/setup` | ❌ (first-run) | Create admin |
| PATCH | `/api/auth/password` | ✅ | Change password |

### User Management (Admin/Guardian)

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/api/users` | admin | List users |
| POST | `/api/users` | admin | Create user |
| GET | `/api/users/{id}` | admin/guardian | Get user |
| PATCH | `/api/users/{id}` | admin | Update user |
| DELETE | `/api/users/{id}` | admin | Deactivate user |
| POST | `/api/users/{id}/reset-password` | admin | Reset password |

---

## 5. Data Isolation

All existing tables include `user_id`. Phase 5 enforces scoping:

```python
class UserScopedRepository:
    def __init__(self, db: Database, user_id: str):
        self.db = db
        self.user_id = user_id
    
    async def get_messages(self, limit: int = 50) -> list:
        return await self.db.fetchall(
            "SELECT * FROM messages WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            [self.user_id, limit]
        )
```

Migration assigns existing `default_user` data to the new admin account.

---

## 6. Configuration

```bash
AUTH_ENABLED=true
SESSION_TTL_HOURS=24
CHILD_SESSION_TTL_HOURS=4
MAX_LOGIN_ATTEMPTS=5
LOGIN_LOCK_MINUTES=15
BCRYPT_COST_FACTOR=12
```
