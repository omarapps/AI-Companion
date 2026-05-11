from __future__ import annotations

from sqlalchemy import Column, String, Text, Boolean, DateTime

from backend.database import Base
from backend.models.db import gen_id, _utcnow


class Rule(Base):
    __tablename__ = "rules"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, nullable=False, default="default_user")
    name = Column(String, nullable=True)
    condition = Column(Text, nullable=False)
    action = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    trigger_type = Column(String, default="scheduled")
    trigger_config = Column(Text, nullable=True)
    last_triggered = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
