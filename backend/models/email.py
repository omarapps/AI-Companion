from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer

from backend.database import Base
from backend.models.db import gen_id, _utcnow


class EmailMessage(Base):
    __tablename__ = "email_messages"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, nullable=False, default="default_user")
    message_id = Column(String, nullable=False, unique=True)
    thread_id = Column(String, nullable=True)
    from_address = Column(String, nullable=False)
    from_name = Column(String, nullable=True)
    to_addresses = Column(Text, nullable=True)
    subject = Column(String, nullable=True)
    body_text = Column(Text, nullable=True)
    body_html = Column(Text, nullable=True)
    received_at = Column(DateTime, nullable=False)
    fetched_at = Column(DateTime, default=_utcnow)
    classification = Column(String, nullable=True)
    summary = Column(Text, nullable=True)
    notified = Column(Boolean, default=False)
    is_read = Column(Boolean, default=False)
    labels = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
