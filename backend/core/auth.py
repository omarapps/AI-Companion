from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import AppConfig
from backend.models.user import User, Session, AuditLog
from backend.utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_PERMISSIONS = {
    "adult": {
        "chat": True, "internet": True, "files": True, "email": True,
        "microphone": True, "system_commands": False, "admin": False,
    },
    "child": {
        "chat": True, "internet": False, "files": False, "email": False,
        "microphone": True, "system_commands": False, "admin": False,
    },
    "admin": {
        "chat": True, "internet": True, "files": True, "email": True,
        "microphone": True, "system_commands": True, "admin": True,
    },
    "guardian": {
        "chat": True, "internet": True, "files": True, "email": True,
        "microphone": True, "system_commands": True, "admin": True,
    },
}


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    return f"{salt}:{hashlib.sha256((salt + password).encode()).hexdigest()}"


def verify_password(password: str, hash_str: str) -> bool:
    salt, hsh = hash_str.split(":", 1)
    return hsh == hashlib.sha256((salt + password).encode()).hexdigest()


def generate_token() -> str:
    return f"tok_{uuid.uuid4().hex}{secrets.token_hex(16)}"


class AuthService:
    def __init__(self, config: Optional[AppConfig] = None):
        self.config = config or AppConfig()

    async def create_user(self, session: AsyncSession, username: str, password: str,
                          role: str = "adult", display_name: Optional[str] = None,
                          parent_id: Optional[str] = None) -> User:
        existing = await session.execute(select(User).where(User.username == username))
        if existing.scalar_one_or_none():
            raise ValueError("Username already exists")
        user = User(
            username=username,
            display_name=display_name or username,
            password_hash=hash_password(password),
            role=role,
            permissions=DEFAULT_PERMISSIONS.get(role, DEFAULT_PERMISSIONS["adult"]),
            parent_id=parent_id,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    async def login(self, session: AsyncSession, username: str, password: str) -> Optional[dict]:
        result = await session.execute(select(User).where(User.username == username, User.is_active == True))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.password_hash):
            return None
        token = generate_token()
        sess = Session(
            user_id=user.id,
            token=token,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )
        session.add(sess)
        await session.commit()
        return {"token": token, "user_id": user.id, "username": user.username, "role": user.role}

    async def validate_token(self, session: AsyncSession, token: str) -> Optional[User]:
        result = await session.execute(
            select(Session).where(Session.token == token, Session.expires_at > datetime.now(timezone.utc))
        )
        sess = result.scalar_one_or_none()
        if not sess:
            return None
        user_result = await session.execute(select(User).where(User.id == sess.user_id, User.is_active == True))
        return user_result.scalar_one_or_none()

    async def check_permission(self, user: User, permission: str) -> bool:
        perms = user.permissions or DEFAULT_PERMISSIONS.get(user.role, {})
        return perms.get(permission, False)

    async def log_audit(self, session: AsyncSession, user_id: str, action: str,
                        resource: Optional[str] = None, detail: Optional[str] = None,
                        allowed: bool = True, reason: Optional[str] = None,
                        ip_address: Optional[str] = None):
        log = AuditLog(
            user_id=user_id, action=action, resource=resource,
            detail=detail, allowed=allowed, reason=reason, ip_address=ip_address,
        )
        session.add(log)
        await session.commit()

    async def get_user_by_id(self, session: AsyncSession, user_id: str) -> Optional[User]:
        result = await session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def list_users(self, session: AsyncSession) -> list[User]:
        result = await session.execute(select(User).order_by(User.created_at.desc()))
        return list(result.scalars().all())

    async def update_user(self, session: AsyncSession, user_id: str, updates: dict) -> Optional[User]:
        user = await self.get_user_by_id(session, user_id)
        if not user:
            return None
        if "role" in updates:
            user.role = updates["role"]
            user.permissions = DEFAULT_PERMISSIONS.get(updates["role"], DEFAULT_PERMISSIONS["adult"])
        if "is_active" in updates:
            user.is_active = updates["is_active"]
        if "permissions" in updates:
            user.permissions = {**(user.permissions or {}), **updates["permissions"]}
        if "password" in updates:
            user.password_hash = hash_password(updates["password"])
        await session.commit()
        await session.refresh(user)
        return user

    async def get_audit_logs(self, session: AsyncSession, limit: int = 100, offset: int = 0,
                              user_id: Optional[str] = None) -> tuple[list[AuditLog], int]:
        query = select(AuditLog).order_by(AuditLog.created_at.desc())
        if user_id:
            query = query.where(AuditLog.user_id == user_id)
        count_query = select(type(AuditLog.id)).select_from(AuditLog)
        if user_id:
            count_query = count_query.where(AuditLog.user_id == user_id)
        total_result = await session.execute(count_query)
        total = len(total_result.all())
        result = await session.execute(query.offset(offset).limit(limit))
        return list(result.scalars().all()), total
