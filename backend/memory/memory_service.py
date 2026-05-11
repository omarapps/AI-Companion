from __future__ import annotations

import asyncio
from datetime import datetime, timezone, timedelta
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import AppConfig
from backend.models.db import Message as DBMessage
from backend.repositories.conversation_repo import ConversationRepository
from backend.repositories.memory_repo import FactRepository, TaskRepository, EventRepository, PreferenceRepository
from backend.memory.vector_store import VectorStore
from backend.utils.logger import get_logger

logger = get_logger(__name__)

VECTOR_SEARCH_TOP_K = 5


class MemoryContext:
    def __init__(self):
        self.user_facts: list[dict] = []
        self.active_tasks: list[dict] = []
        self.upcoming_events: list[dict] = []
        self.recent_messages: list[dict] = []
        self.relevant_memories: list[dict] = []
        self.preferences: list[dict] = []
        self.token_estimate: int = 0


class MemoryService:
    def __init__(self, session: AsyncSession, config: Optional[AppConfig] = None):
        self.session = session
        self.config = config or AppConfig()
        self.conv_repo = ConversationRepository(session)
        self.fact_repo = FactRepository(session)
        self.task_repo = TaskRepository(session)
        self.event_repo = EventRepository(session)
        self.pref_repo = PreferenceRepository(session)
        self._vector_store: Optional[VectorStore] = None

    @property
    def vector_store(self) -> VectorStore:
        if self._vector_store is None:
            self._vector_store = VectorStore(self.config)
        return self._vector_store

    async def get_context_for_prompt(self, conv_id: str, user_id: str = "default_user",
                                     current_message: Optional[str] = None) -> MemoryContext:
        ctx = MemoryContext()

        facts = await self.fact_repo.list(user_id)
        ctx.user_facts = [
            {"category": f.category, "key": f.key, "value": f.value, "confidence": f.confidence}
            for f in facts
        ]

        tasks = await self.task_repo.list(user_id, status="open")
        ctx.active_tasks = [
            {"title": t.title, "priority": t.priority, "due_date": t.due_date.isoformat() if t.due_date else None}
            for t in tasks
        ]

        now = datetime.now(timezone.utc)
        week_later = now + timedelta(days=7)
        events = await self.event_repo.list(user_id, from_date=now, to_date=week_later)
        ctx.upcoming_events = [
            {"title": e.title, "start_time": e.start_time.isoformat(), "location": e.location}
            for e in events
        ]

        prefs = await self.pref_repo.list(user_id)
        ctx.preferences = [
            {"domain": p.domain, "key": p.key, "value": p.value}
            for p in prefs
        ]

        messages, _ = await self.conv_repo.get_messages(conv_id, limit=30)
        ctx.recent_messages = [
            {"role": m.role, "content": m.content, "created_at": m.created_at.isoformat() if m.created_at else None}
            for m in messages
        ]

        # Semantic memory retrieval via ChromaDB
        try:
            query_text = current_message or (
                next((m["content"] for m in reversed(ctx.recent_messages) if m["role"] == "user"), None)
            )
            if query_text and VectorStore.should_embed(query_text):
                search_results = await self._search_vector_store(query_text)
                ctx.relevant_memories = search_results[:VECTOR_SEARCH_TOP_K]
        except Exception as e:
            logger.warning("vector_search_skipped", error=str(e))

        ctx.token_estimate = (
            len(ctx.user_facts) * 30 +
            len(ctx.active_tasks) * 25 +
            len(ctx.upcoming_events) * 20 +
            len(ctx.preferences) * 15 +
            len(ctx.recent_messages) * 40 +
            len(ctx.relevant_memories) * 50
        )

        return ctx

    async def _search_vector_store(self, query: str) -> list[dict]:
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(None, self.vector_store.search, query, VECTOR_SEARCH_TOP_K)
        return results

    async def save_message(self, conv_id: str, role: str, content: str,
                           model: Optional[str] = None, provider: Optional[str] = None,
                           token_count: Optional[int] = None, user_id: str = "default_user") -> DBMessage:
        return await self.conv_repo.save_message(
            conv_id=conv_id, role=role, content=content,
            model=model, provider=provider, token_count=token_count, user_id=user_id,
        )

    async def get_facts(self, user_id: str = "default_user", category: Optional[str] = None) -> list[dict]:
        facts = await self.fact_repo.list(user_id, category)
        return [self._fact_to_dict(f) for f in facts]

    async def add_fact(self, user_id: str, category: str, key: str, value: str,
                       confidence: float = 1.0, source_message_id: Optional[str] = None) -> dict:
        fact = await self.fact_repo.create(user_id, category, key, value, confidence, source_message_id)
        return self._fact_to_dict(fact)

    async def update_fact(self, fact_id: str, updates: dict) -> Optional[dict]:
        fact = await self.fact_repo.update(fact_id, updates)
        return self._fact_to_dict(fact) if fact else None

    async def delete_fact(self, fact_id: str) -> bool:
        return await self.fact_repo.delete(fact_id)

    async def get_tasks(self, user_id: str = "default_user", status: Optional[str] = None) -> list[dict]:
        tasks = await self.task_repo.list(user_id, status)
        return [self._task_to_dict(t) for t in tasks]

    async def add_task(self, user_id: str, title: str, **kwargs) -> dict:
        task = await self.task_repo.create(user_id, title, **kwargs)
        return self._task_to_dict(task)

    async def update_task(self, task_id: str, updates: dict) -> Optional[dict]:
        task = await self.task_repo.update(task_id, updates)
        return self._task_to_dict(task) if task else None

    async def delete_task(self, task_id: str) -> bool:
        return await self.task_repo.delete(task_id)

    async def get_events(self, user_id: str = "default_user",
                         from_date: Optional[datetime] = None, to_date: Optional[datetime] = None) -> list[dict]:
        events = await self.event_repo.list(user_id, from_date, to_date)
        return [self._event_to_dict(e) for e in events]

    async def add_event(self, user_id: str, title: str, start_time: datetime, **kwargs) -> dict:
        event = await self.event_repo.create(user_id, title, start_time, **kwargs)
        return self._event_to_dict(event)

    async def delete_event(self, event_id: str) -> bool:
        return await self.event_repo.delete(event_id)

    async def get_preferences(self, user_id: str = "default_user", domain: Optional[str] = None) -> list[dict]:
        prefs = await self.pref_repo.list(user_id, domain)
        return [{"id": p.id, "domain": p.domain, "key": p.key, "value": p.value,
                 "created_at": p.created_at.isoformat() if p.created_at else None,
                 "updated_at": p.updated_at.isoformat() if p.updated_at else None}
                for p in prefs]

    async def add_preference(self, user_id: str, domain: str, key: str, value: str) -> dict:
        pref = await self.pref_repo.set(user_id, domain, key, value)
        return {"id": pref.id, "domain": pref.domain, "key": pref.key, "value": pref.value,
                "created_at": pref.created_at.isoformat() if pref.created_at else None,
                "updated_at": pref.updated_at.isoformat() if pref.updated_at else None}

    async def delete_preference(self, pref_id: str) -> bool:
        return await self.pref_repo.delete(pref_id)

    async def get_stats(self, user_id: str = "default_user") -> dict:
        facts_count = await self.fact_repo.count(user_id)
        tasks_count = await self.task_repo.count_by_status(user_id)
        events_count = await self.event_repo.count_upcoming(user_id)
        conv = await self.conv_repo.get_or_create_active(user_id)
        msg_count = await self.conv_repo.count_messages(conv.id)

        return {
            "total_messages": msg_count,
            "total_facts": facts_count,
            "total_tasks": tasks_count,
            "total_events": {"upcoming": events_count},
        }

    @staticmethod
    def _fact_to_dict(f) -> dict:
        return {
            "id": f.id, "category": f.category, "key": f.key, "value": f.value,
            "confidence": f.confidence, "source_summary": f.source_summary,
            "learned_at": f.learned_at.isoformat() if f.learned_at else None,
            "updated_at": f.updated_at.isoformat() if f.updated_at else None,
        }

    @staticmethod
    def _task_to_dict(t) -> dict:
        return {
            "id": t.id, "title": t.title, "description": t.description,
            "status": t.status, "priority": t.priority,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "tags": t.tags, "source_summary": t.source_summary,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "completed_at": t.completed_at.isoformat() if t.completed_at else None,
        }

    @staticmethod
    def _event_to_dict(e) -> dict:
        return {
            "id": e.id, "title": e.title, "description": e.description,
            "start_time": e.start_time.isoformat() if e.start_time else None,
            "end_time": e.end_time.isoformat() if e.end_time else None,
            "location": e.location, "source_summary": e.source_summary,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
