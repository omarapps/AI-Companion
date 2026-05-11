from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.chat import ChatRequest, ChatResponse
from backend.core.chat_service import ChatService

router = APIRouter()
chat_service = ChatService()


@router.post("/api/chat")
async def chat(request: ChatRequest, session: AsyncSession = Depends(get_session)):
    if request.options.stream:
        return StreamingResponse(
            chat_service.stream_chat(request, session),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    return await chat_service.complete_chat(request, session)
