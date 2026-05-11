from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.auth import AuthService
from backend.database import get_session
from backend.core.content_filter import ContentFilter

router = APIRouter()
auth_service = AuthService()


@router.post("/api/auth/register")
async def register(body: dict, session: AsyncSession = Depends(get_session)):
    username = body.get("username", "")
    password = body.get("password", "")
    role = body.get("role", "adult")
    if not username or not password:
        raise HTTPException(status_code=400, detail="Username and password required")
    if len(password) < 4:
        raise HTTPException(status_code=400, detail="Password too short")
    try:
        user = await auth_service.create_user(session, username, password, role=role)
        return {"id": user.id, "username": user.username, "role": user.role}
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.post("/api/auth/login")
async def login(body: dict, session: AsyncSession = Depends(get_session)):
    result = await auth_service.login(session, body.get("username", ""), body.get("password", ""))
    if not result:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return result


@router.get("/api/auth/me")
async def get_me(authorization: str = Header(default=""), session: AsyncSession = Depends(get_session)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = authorization[7:]
    user = await auth_service.validate_token(session, token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "role": user.role,
        "permissions": user.permissions,
    }


@router.get("/api/admin/users")
async def list_users(authorization: str = Header(default=""), session: AsyncSession = Depends(get_session)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = await auth_service.validate_token(session, authorization[7:])
    if not user or not await auth_service.check_permission(user, "admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    users = await auth_service.list_users(session)
    return {
        "users": [
            {"id": u.id, "username": u.username, "display_name": u.display_name,
             "role": u.role, "is_active": u.is_active, "permissions": u.permissions,
             "created_at": u.created_at.isoformat() if u.created_at else None}
            for u in users
        ],
    }


@router.patch("/api/admin/users/{user_id}")
async def update_user(user_id: str, body: dict,
                      authorization: str = Header(default=""),
                      session: AsyncSession = Depends(get_session)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    admin = await auth_service.validate_token(session, authorization[7:])
    if not admin or not await auth_service.check_permission(admin, "admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    user = await auth_service.update_user(session, user_id, body)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user.id, "username": user.username, "role": user.role, "is_active": user.is_active}


@router.get("/api/admin/audit")
async def get_audit_logs(
    limit: int = 100, offset: int = 0, user_id: str = "",
    authorization: str = Header(default=""),
    session: AsyncSession = Depends(get_session),
):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")
    admin = await auth_service.validate_token(session, authorization[7:])
    if not admin or not await auth_service.check_permission(admin, "admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    logs, total = await auth_service.get_audit_logs(
        session, limit=limit, offset=offset,
        user_id=user_id or None,
    )
    return {
        "logs": [
            {
                "id": l.id, "user_id": l.user_id, "action": l.action,
                "resource": l.resource, "detail": l.detail,
                "allowed": l.allowed, "reason": l.reason,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ],
        "total": total,
    }


@router.post("/api/chat/check")
async def check_message(body: dict, session: AsyncSession = Depends(get_session),
                        authorization: str = Header(default="")):
    message = body.get("message", "")
    role = "adult"
    if authorization.startswith("Bearer "):
        user = await auth_service.validate_token(session, authorization[7:])
        if user:
            role = user.role
    filter_ = ContentFilter()
    result = filter_.check_message(message, user_role=role)
    return result
