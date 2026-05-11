# RFC-019: Authentication & Session Management

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 5

---

## Summary

This RFC defines the authentication system for multi-user support: local password-based auth with bcrypt, cryptographically secure session tokens stored in HTTP-only cookies, and a first-run setup wizard for initial admin creation.

---

## Motivation

Phases 1–4 assume a single user (`default_user`). Phase 5 introduces multiple users with different trust levels. We need:

1. **Identity** — who is this person?
2. **Sessions** — keep them logged in securely
3. **Isolation** — prevent users from seeing each other's data
4. **Child safety** — shorter sessions, auto-logout on idle

---

## Design

### Why Local Auth (Not OAuth/SSO)

| Alternative | Why Rejected |
|---|---|
| Google OAuth | Requires internet, external dependency, children may not have Google accounts |
| Passkeys/WebAuthn | Excellent but complex, requires hardware support, v2 candidate |
| No auth (trust-based) | Unsafe with children, no data isolation |
| **Local password + bcrypt** ✅ | Simple, offline-capable, battle-tested, no external deps |

### Password Security

```python
# Using passlib with bcrypt
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,      # ~250ms to hash — good balance
)

# Hash: pwd_context.hash("user_password")
# Verify: pwd_context.verify("user_password", hash)
```

### Session Strategy

```
Login success
    │
    ├──► Generate token: secrets.token_urlsafe(32)  (256-bit entropy)
    │
    ├──► Store in DB: sessions table (user_id, token, expires_at)
    │
    ├──► Set cookie:
    │    Set-Cookie: session_token={token};
    │                HttpOnly;         ← JS cannot read it
    │                Secure;           ← HTTPS only (relaxed for localhost)
    │                SameSite=Strict;  ← No CSRF
    │                Path=/;
    │                Max-Age={ttl};
    │
    └──► Frontend stores NO token — cookie is automatic
```

**Why HTTP-only cookies over localStorage tokens:**
- **XSS-safe** — JavaScript cannot access the token
- **CSRF-safe** — `SameSite=Strict` prevents cross-origin requests
- **Automatic** — browser sends cookie on every request, no client-side token management

### Account Lockout

```
Login attempt fails
    │
    ├──► Increment failed_login_count
    │
    ├──► If count >= 5:
    │    ├── Set status = "locked"
    │    ├── Set locked_until = now + 15 minutes
    │    └── Return "Account locked, try again in 15 minutes"
    │
    └──► If count < 5:
         └── Return "Invalid credentials" (generic — no user enumeration)
```

### First-Run Setup

```
Server starts → count users in DB
    │
    ├── count > 0 → Normal mode (require login)
    │
    └── count == 0 → Setup mode
         ├── Only /api/auth/setup endpoint accessible
         ├── All other endpoints return 503 "Setup required"
         ├── Frontend shows setup wizard
         │    ├── Create admin username + password
         │    ├── Set display name
         │    └── Optional: create additional users
         └── After setup → restart into normal mode
```

---

## Decision

Use **local bcrypt password authentication** with **HTTP-only secure cookies** for session management. Sessions are stored in SQLite with configurable TTL (24h adult, 4h child). Account lockout after 5 failed attempts for 15 minutes. First launch triggers a setup wizard to create the initial admin. No external auth dependencies — everything works offline.
