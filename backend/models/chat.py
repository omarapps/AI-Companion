from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant" | "system"
    content: str
    timestamp: Optional[datetime] = None


class ChatOptions(BaseModel):
    temperature: float = 0.7
    max_tokens: int = 4096
    stream: bool = True


class Attachment(BaseModel):
    type: str  # "image" | "file"
    name: str
    content_type: str
    url: str
    size: int = 0


class ChatRequest(BaseModel):
    message: str
    model: Optional[str] = None
    conversation_id: Optional[str] = None
    history: list[ChatMessage] = []
    options: ChatOptions = ChatOptions()
    audio_transcript: Optional[str] = None
    attachments: list[Attachment] = []

    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("message must not be empty")
        return v


class ChatResponse(BaseModel):
    id: str
    role: str = "assistant"
    content: str
    model: str
    provider: str
    usage: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
