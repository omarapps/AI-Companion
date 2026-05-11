# Phase 5 — Governance & Parental Controls: Overview Specification

> **Version:** 1.0 | **Status:** Draft | **Created:** 2026-05-09  
> **Depends On:** Phase 1–4

---

## 1. Executive Summary

Phase 5 transforms the companion from a **single-user tool** into a **family-safe, multi-user platform** with fine-grained access control. The system now supports multiple users with distinct roles (admin, adult, child, guardian), enforces granular permissions on every operation, filters content based on user profile and age, and provides a comprehensive audit trail for transparency and parental oversight.

This is the phase where the companion earns **trust** — ensuring it is safe for every member of the household.

---

## 2. Scope Boundaries

| In Scope | Out of Scope |
|---|---|
| Multi-user accounts with role-based access | External identity providers (OAuth/SAML for users) |
| Local authentication (password + PIN) | Biometric authentication (fingerprint, face) |
| Role-based permissions (RBAC) | Attribute-based access control (ABAC) |
| Content filtering (topic blocklist, prompt guard) | AI-generated image filtering |
| Parental control dashboard | Mobile parental control app |
| Activity logs & audit trail | SIEM integration / log shipping |
| Weekly reports for guardians | Real-time parental surveillance |
| Child-safe response modes | Age-verification via external services |
| Session management | SSO / federated authentication |
| Per-user memory isolation | Cross-user memory sharing |

---

## 3. Success Criteria

| # | Criterion | Measurable |
|---|---|---|
| 1 | **Multi-User** | Create 3+ user accounts with different roles — each sees their own memory and history |
| 2 | **Authentication** | Login with username/password, sessions persist across browser restarts |
| 3 | **Permissions** | Child user cannot access email or execute system commands, even if asked |
| 4 | **Content Filter** | Child asks about restricted topic → polite refusal + safe alternative |
| 5 | **Parental Dashboard** | Guardian logs in and sees child's activity summary, topics discussed, blocks |
| 6 | **Audit Trail** | Every LLM call, tool use, and access decision is logged with reason |
| 7 | **Reports** | Guardian receives weekly summary: topics, usage time, blocked attempts |
| 8 | **Isolation** | User A cannot see User B's memories, conversations, or notifications |

---

## 4. System Context (Phase 5 Additions)

```
┌─────────────────────────────────────────────────────────────────┐
│                      User's Local Machine                       │
│                                                                 │
│  ┌──────────────┐              ┌────────────────────────────┐  │
│  │   Frontend   │◄────────────►│         Backend            │  │
│  │              │              │                            │  │
│  │ + Login Page │              │ ┌────────────────────────┐ │  │
│  │ + User Mgmt  │              │ │   Auth Middleware ←NEW │ │  │
│  │ + Parental   │              │ │   ┌──────────────────┐ │ │  │
│  │   Dashboard  │              │ │   │ Permission Guard │ │ │  │
│  │ + Audit View │              │ │   │ Content Filter   │ │ │  │
│  │              │              │ │   │ Prompt Guard     │ │ │  │
│  └──────────────┘              │ │   │ Audit Logger     │ │ │  │
│                                │ │   └──────────────────┘ │ │  │
│                                │ └────────────────────────┘ │  │
│                                │                            │  │
│                                │ ┌─────────────────────┐    │  │
│                                │ │  Users & Roles DB   │    │  │
│                                │ │  Permissions DB     │    │  │
│                                │ │  Audit Log DB       │    │  │
│                                │ └─────────────────────┘    │  │
│                                └────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. User Roles

```
┌─────────────────────────────────────────────────────┐
│                    Role Hierarchy                     │
│                                                       │
│  ┌───────────┐                                       │
│  │   admin   │ ← Full system control                 │
│  │ (المدير)  │   Can manage all users & settings     │
│  └─────┬─────┘                                       │
│        │                                             │
│  ┌─────▼─────┐   ┌───────────┐                      │
│  │  guardian  │   │   adult   │                      │
│  │(ولي الأمر)│   │  (بالغ)   │ ← Full features,     │
│  └─────┬─────┘   └───────────┘   no admin panel     │
│        │ oversees                                     │
│  ┌─────▼─────┐                                       │
│  │   child   │ ← Restricted features,               │
│  │  (طفل)   │   filtered content,                   │
│  └───────────┘   monitored activity                  │
└─────────────────────────────────────────────────────┘
```

| Role | System Settings | Manage Users | Email/Calendar | Execute Commands | Unrestricted Content | View Audit Logs |
|---|---|---|---|---|---|---|
| **admin** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **guardian** | ❌ | ✅ (children only) | ✅ | ✅ | ✅ | ✅ (own + children) |
| **adult** | ❌ | ❌ | ✅ | Configurable | ✅ | ✅ (own only) |
| **child** | ❌ | ❌ | ❌ | ❌ | ❌ (filtered) | ❌ |

---

## 6. Request Lifecycle with Governance

```
User sends request
    │
    ├──► [1] Auth Middleware: Validate session token
    │    └── Invalid → 401 Unauthorized
    │
    ├──► [2] Permission Guard: Check if user can perform this action
    │    └── Denied → 403 + log denial reason
    │
    ├──► [3] Content Filter: Scan request for restricted topics
    │    ├── Blocked topic (child) → Polite refusal + safe alternative
    │    └── Sensitive topic (any) → Flag for post-response review
    │
    ├──► [4] Prompt Guard: Inject role-specific system prompt constraints
    │    └── Child → age-appropriate language, topic restrictions
    │
    ├──► [5] Process request (LLM call, tool use, etc.)
    │
    ├──► [6] Response Filter: Verify response doesn't contain restricted content
    │    └── Violation → Regenerate or sanitize
    │
    └──► [7] Audit Logger: Log everything
         ├── Request details (sanitized)
         ├── User role, permissions checked
         ├── Tools invoked
         ├── Content filter decisions
         └── Response metadata
```

---

## 7. Non-Functional Requirements

### 7.1 Performance

| Metric | Target |
|---|---|
| Auth middleware overhead | < 5ms per request |
| Permission check | < 2ms per operation |
| Content filter scan | < 50ms per message |
| Session validation | < 3ms (cached) |
| Audit log write | < 10ms (async) |

### 7.2 Security

- Passwords hashed with **bcrypt** (cost factor 12)
- Session tokens: cryptographically random, 256-bit
- Session expiry: configurable (default 24h, child accounts 4h)
- CSRF protection on all state-changing endpoints
- Rate limiting on login endpoint (5 attempts / 15 min)
- No plaintext credentials in logs, memory, or error messages

### 7.3 Privacy

- Per-user data isolation: conversations, memories, notifications are user-scoped
- Child data minimization: reduced logging detail, no long-term sensitive storage
- Guardian access is read-only on child data (cannot modify child's conversations)
- Audit logs retained for 90 days (configurable), then auto-purged

---

## 8. Technology Decisions

| Component | Technology | Rationale |
|---|---|---|
| Password Hashing | bcrypt (via `passlib`) | Industry standard, adaptive cost factor |
| Session Tokens | `secrets.token_urlsafe(32)` | Cryptographically secure |
| Session Storage | SQLite `sessions` table | Consistent with local-first approach |
| Content Classification | LLM-based + keyword blocklist | Hybrid for accuracy + speed |
| Audit Storage | SQLite `audit_log` table | Queryable, local, structured |
| Report Generation | LLM summarization | Natural language weekly reports |
| Frontend Auth | React Context + HTTP-only cookies | Secure, no token in localStorage |

---

## 9. Deliverables (3 Sprints)

### Sprint 1 (Days 1–7): Authentication & User Management
- Users table and role system
- Registration / login / logout endpoints
- Session management with secure tokens
- Auth middleware on all protected routes
- Login page and user switcher in frontend
- Admin user management page

### Sprint 2 (Days 8–14): Permissions & Content Filtering
- Permissions table and RBAC engine
- Permission guard middleware
- Content filter (blocklist + LLM classification)
- Prompt guard (role-specific system prompt injection)
- Response filter for child accounts
- Permission denied UI feedback

### Sprint 3 (Days 15–21): Audit, Parental Controls & Reports
- Audit log table and async logger
- Audit log viewer (admin/guardian)
- Parental control dashboard
- Child activity summary view
- Weekly report generation job (APScheduler)
- Guardian notification on blocked content attempts
- End-to-end integration testing

---

## 10. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|---|---|---|---|
| Child bypasses content filter via prompt injection | 🔴 High | Medium | Multi-layer filtering (pre + post), prompt hardening |
| Session hijacking on shared device | 🔴 High | Low | Short session TTL for children, auto-logout on idle |
| Over-filtering blocks legitimate educational content | 🟡 Medium | High | Configurable sensitivity levels, guardian override |
| Audit log grows too large | 🟡 Medium | Medium | 90-day retention, async pruning job |
| Password forgotten (no email recovery) | 🟡 Medium | Medium | Admin can reset any user's password |
| Content filter adds latency | 🟡 Medium | Low | Keyword pre-filter (fast) + LLM only when needed |
| Guardian surveillance feels invasive to older children | 🟡 Medium | Medium | Age-appropriate privacy levels, summary-only reports |

---

## 11. Dependencies on Future Phases

| Future Need | Phase 5 Design Decision |
|---|---|
| Skills system (Phase 6) | Permission system supports skill-level permissions |
| Multi-device (Phase 6) | Session tokens are device-agnostic, ready for sync |
| Platform expansion (Phase 6) | Auth system uses standard HTTP auth, not browser-specific |
