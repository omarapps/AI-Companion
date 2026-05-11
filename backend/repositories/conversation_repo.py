from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.db import Conversation, Message


class ConversationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_active(self, user_id: str = "default_user") -> Conversation:
        result = await self.session.execute(
            select(Conversation).where(
                Conversation.user_id == user_id,
                Conversation.is_active == True,
            ).order_by(Conversation.updated_at.desc()).limit(1)
        )
        conv = result.scalar_one_or_none()
        if conv:
            return conv
        conv = Conversation(user_id=user_id, title="المحادثة الرئيسية", is_active=True)
        self.session.add(conv)
        await self.session.commit()
        await self.session.refresh(conv)
        return conv

    async def get_by_id(self, conv_id: str) -> Optional[Conversation]:
        result = await self.session.execute(
            select(Conversation).where(Conversation.id == conv_id)
        )
        return result.scalar_one_or_none()

    async def list_conversations(self, user_id: str = "default_user", limit: int = 20, offset: int = 0) -> list[Conversation]:
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def update_title(self, conv_id: str, title: str) -> None:
        await self.session.execute(
            select(Conversation).where(Conversation.id == conv_id)
        )
        conv = await self.get_by_id(conv_id)
        if conv:
            conv.title = title
            conv.updated_at = datetime.now(timezone.utc)
            await self.session.commit()

    async def get_messages(
        self, conv_id: str, limit: int = 50, before: Optional[datetime] = None
    ) -> tuple[list[Message], bool]:
        query = select(Message).where(
            Message.conversation_id == conv_id,
            Message.role.in_(["user", "assistant"]),
        )
        if before:
            query = query.where(Message.created_at < before)
        query = query.order_by(Message.created_at.desc()).limit(limit + 1)

        result = await self.session.execute(query)
        messages = list(result.scalars().all())
        has_more = len(messages) > limit
        if has_more:
            messages = messages[:limit]
        messages.reverse()
        return messages, has_more

    async def save_message(
        self, conv_id: str, role: str, content: str,
        model: Optional[str] = None, provider: Optional[str] = None,
        token_count: Optional[int] = None, user_id: str = "default_user",
    ) -> Message:
        msg = Message(
            conversation_id=conv_id,
            user_id=user_id,
            role=role,
            content=content,
            model=model,
            provider=provider,
            token_count=token_count,
            created_at=datetime.now(timezone.utc),
        )
        self.session.add(msg)

        await self.session.execute(
            select(Conversation).where(Conversation.id == conv_id)
        )
        conv = await self.get_by_id(conv_id)
        if conv:
            conv.message_count = (conv.message_count or 0) + 1
            conv.updated_at = datetime.now(timezone.utc)

        await self.session.commit()
        await self.session.refresh(msg)
        return msg

    async def count_conversations(self, user_id: str = "default_user") -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id)
        )
        return result.scalar() or 0

    async def count_messages(self, conv_id: str) -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Message).where(Message.conversation_id == conv_id)
        )
        return result.scalar() or 0
