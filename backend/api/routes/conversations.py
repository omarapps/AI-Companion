from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.repositories.conversation_repo import ConversationRepository
from backend.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.get("/api/conversations")
async def list_conversations(
    limit: int = 20, offset: int = 0,
    session: AsyncSession = Depends(get_session),
):
    repo = ConversationRepository(session)
    conversations = await repo.list_conversations(limit=limit, offset=offset)
    total = await repo.count_conversations()
    return {
        "conversations": [
            {
                "id": c.id, "title": c.title, "summary": c.summary,
                "message_count": c.message_count,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
                "is_active": c.is_active,
            }
            for c in conversations
        ],
        "total": total,
        "has_more": (offset + limit) < total,
    }


@router.get("/api/conversations/{conv_id}/messages")
async def get_messages(
    conv_id: str, limit: int = 50, before: Optional[str] = None,
    session: AsyncSession = Depends(get_session),
):
    repo = ConversationRepository(session)
    conv = await repo.get_by_id(conv_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    before_dt = datetime.fromisoformat(before) if before else None
    messages, has_more = await repo.get_messages(conv_id, limit=limit, before=before_dt)
    total = await repo.count_messages(conv_id)

    return {
        "messages": [
            {
                "id": m.id, "role": m.role, "content": m.content,
                "model": m.model, "provider": m.provider,
                "token_count": m.token_count,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ],
        "total": total,
        "has_more": has_more,
        "next_cursor": messages[0].created_at.isoformat() if messages and has_more else None,
    }
