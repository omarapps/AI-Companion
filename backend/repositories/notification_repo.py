from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.notifications import Notification


class NotificationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, user_id: str, title: str, body: str, category: str = "info", priority: int = 0) -> Notification:
        n = Notification(user_id=user_id, title=title, body=body, category=category, priority=priority)
        self.session.add(n)
        await self.session.commit()
        await self.session.refresh(n)
        return n

    async def list(self, user_id: str = "default_user", limit: int = 50) -> list[Notification]:
        result = await self.session.execute(
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def dismiss(self, notification_id: str) -> bool:
        result = await self.session.execute(
            update(Notification)
            .where(Notification.id == notification_id)
            .values(dismissed=True)
        )
        await self.session.commit()
        return result.rowcount > 0

    async def dismiss_all(self, user_id: str = "default_user") -> int:
        result = await self.session.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.dismissed == False)
            .values(dismissed=True)
        )
        await self.session.commit()
        return result.rowcount

    async def count_unread(self, user_id: str = "default_user") -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Notification)
            .where(Notification.user_id == user_id, Notification.dismissed == False)
        )
        return result.scalar() or 0
