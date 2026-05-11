# RFC-020: Role-Based Access Control (RBAC)

> **Status:** Proposed  
> **Author:** System Architect  
> **Created:** 2026-05-09  
> **Scope:** Phase 5

---

## Summary

This RFC defines the permission system that controls what each user can do. Every operation in the system passes through a Permission Guard that checks the user's role and custom permissions before executing.

---

## Motivation

With multiple users (admin, guardian, adult, child), we need granular control:
- A child must NOT access email, execute commands, or view adult content
- A guardian must manage their children's permissions but not other users
- An adult has full features but no admin capabilities
- Custom overrides allow per-user fine-tuning

---

## Design

### Why RBAC (Not ABAC)

| Alternative | Why Rejected |
|---|---|
| No permissions (role-only) | Too coarse — can't customize per user |
| ABAC (attribute-based) | Overly complex for a local family app |
| ACL (access control lists) | Good but RBAC is simpler to understand and manage |
| **RBAC + per-user overrides** ✅ | Role defaults + customizable, best balance |

### Permission Check Flow

```
Operation requested (e.g., read email)
    │
    ├──► Check user-specific permission in DB
    │    ├── Found → use it (overrides role default)
    │    └── Not found → fall through to role default
    │
    ├──► Check role default permission
    │    ├── ALLOWED → proceed
    │    ├── ASK → prompt user for confirmation
    │    ├── RESTRICTED → proceed with limits (check restrictions dict)
    │    └── DENIED → reject with 403 + audit log
    │
    └──► Audit log: record check result
```

### Permission Granularity

Permissions follow a `resource.action` pattern:

```
email.read          → Can read emails
email.classify      → Can classify emails
calendar.read       → Can view calendar events
calendar.write      → Can create/edit events
files.read          → Can read files
files.upload        → Can upload files
commands.execute    → Can run system commands
web.search          → Can search the internet
microphone.record   → Can use microphone
automation.rules    → Can manage automation rules
admin.users         → Can manage user accounts
admin.settings      → Can change system settings
admin.audit         → Can view audit logs
```

### Restriction Objects

When `level = "restricted"`, the `restrictions` JSON defines limits:

```json
// Child file access: only specific folders
{
    "resource": "files",
    "action": "read",
    "level": "restricted",
    "restrictions": {
        "allowed_folders": ["/homework", "/shared"],
        "blocked_extensions": [".exe", ".bat", ".sh"]
    }
}

// Child web access: safe search only
{
    "resource": "web",
    "action": "search",
    "level": "restricted",
    "restrictions": {
        "safe_search": true,
        "blocked_domains": ["reddit.com", "4chan.org"]
    }
}
```

### Guardian Scope Limitation

Guardians can only manage permissions for their assigned children:

```python
async def set_child_permission(guardian: User, child_id: str, permission: Permission):
    child = await user_repo.get_by_id(child_id)
    
    if child.guardian_id != guardian.id:
        raise HTTPException(403, "You can only manage your own children")
    
    if child.role != UserRole.CHILD:
        raise HTTPException(400, "Target user is not a child account")
    
    # Cannot elevate beyond guardian's own permissions
    guardian_perm = await perm_repo.get_effective(guardian.id, permission.resource, permission.action)
    if guardian_perm.level == PermissionLevel.DENIED:
        raise HTTPException(403, "Cannot grant permission you don't have")
    
    await perm_repo.set(child_id, permission)
```

---

## Decision

Implement **RBAC with per-user overrides**. Four roles (admin, guardian, adult, child) each have default permission sets. Admins and guardians can customize permissions per user. Permissions use a `resource.action` pattern with four levels: allowed, ask, restricted, denied. Restriction objects allow fine-grained limits (folder access, safe search). Every permission check is audit-logged.
