from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship

from backend.database import Base


def gen_id() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, nullable=False, default="default_user")
    title = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    message_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    is_active = Column(Boolean, default=True)

    messages = relationship("Message", back_populates="conversation", lazy="selectin")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=gen_id)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False)
    user_id = Column(String, nullable=False, default="default_user")
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    model = Column(String, nullable=True)
    provider = Column(String, nullable=True)
    token_count = Column(Integer, nullable=True)
    metadata_ = Column("metadata", Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class UserFact(Base):
    __tablename__ = "user_facts"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, nullable=False, default="default_user")
    category = Column(String, nullable=False)
    key = Column(String, nullable=False)
    value = Column(Text, nullable=False)
    confidence = Column(Float, default=0.8)
    source_message_id = Column(String, ForeignKey("messages.id"), nullable=True)
    source_summary = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    learned_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    expires_at = Column(DateTime, nullable=True)


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, nullable=False, default="default_user")
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String, default="open")
    priority = Column(String, default="medium")
    source_message_id = Column(String, ForeignKey("messages.id"), nullable=True)
    source_summary = Column(Text, nullable=True)
    due_date = Column(DateTime, nullable=True)
    reminder_at = Column(DateTime, nullable=True)
    tags = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class Event(Base):
    __tablename__ = "events"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, nullable=False, default="default_user")
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=True)
    is_all_day = Column(Boolean, default=False)
    location = Column(String, nullable=True)
    recurrence = Column(Text, nullable=True)
    source_message_id = Column(String, ForeignKey("messages.id"), nullable=True)
    source_summary = Column(Text, nullable=True)
    reminder_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class Preference(Base):
    __tablename__ = "preferences"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, nullable=False, default="default_user")
    domain = Column(String, nullable=False)
    key = Column(String, nullable=False)
    value = Column(Text, nullable=False)
    source_message_id = Column(String, ForeignKey("messages.id"), nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class ExtractionLog(Base):
    __tablename__ = "extraction_log"

    id = Column(String, primary_key=True, default=gen_id)
    source_message_id = Column(String, ForeignKey("messages.id"), nullable=False)
    extraction_type = Column(String, nullable=False)
    extracted_data = Column(Text, nullable=False)
    model_used = Column(String, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
