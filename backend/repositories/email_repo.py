from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, func, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.email import EmailMessage


class EmailRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, user_id: str = "default_user", limit: int = 50, offset: int = 0,
                   classification: Optional[str] = None, is_read: Optional[bool] = None) -> list[EmailMessage]:
        query = select(EmailMessage).where(EmailMessage.user_id == user_id)
        if classification:
            query = query.where(EmailMessage.classification == classification)
        if is_read is not None:
            query = query.where(EmailMessage.is_read == is_read)
        query = query.order_by(EmailMessage.received_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, id: str) -> Optional[EmailMessage]:
        result = await self.session.execute(select(EmailMessage).where(EmailMessage.id == id))
        return result.scalar_one_or_none()

    async def get_by_message_id(self, message_id: str) -> Optional[EmailMessage]:
        result = await self.session.execute(select(EmailMessage).where(EmailMessage.message_id == message_id))
        return result.scalar_one_or_none()

    async def create(self, **kwargs) -> EmailMessage:
        obj = EmailMessage(**kwargs)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def update(self, id: str, **updates) -> Optional[EmailMessage]:
        updates["created_at"] = datetime.now(timezone.utc)
        await self.session.execute(
            update(EmailMessage).where(EmailMessage.id == id).values(**updates)
        )
        await self.session.commit()
        return await self.get_by_id(id)

    async def mark_read(self, id: str) -> Optional[EmailMessage]:
        return await self.update(id, is_read=True)

    async def count_unread(self, user_id: str = "default_user") -> int:
        result = await self.session.execute(
            select(func.count()).where(
                EmailMessage.user_id == user_id,
                EmailMessage.is_read == False,
            )
        )
        return result.scalar() or 0

    async def count_unnotified(self, user_id: str = "default_user") -> int:
        result = await self.session.execute(
            select(func.count()).where(
                EmailMessage.user_id == user_id,
                EmailMessage.notified == False,
            )
        )
        return result.scalar() or 0

    async def get_latest_received(self, user_id: str = "default_user") -> Optional[datetime]:
        result = await self.session.execute(
            select(func.max(EmailMessage.received_at)).where(EmailMessage.user_id == user_id)
        )
        return result.scalar()
