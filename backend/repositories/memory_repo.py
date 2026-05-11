from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, func, and_, or_, delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.db import UserFact, Task, Event, Preference, ExtractionLog


class FactRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, user_id: str = "default_user", category: Optional[str] = None, active_only: bool = True) -> list[UserFact]:
        query = select(UserFact).where(UserFact.user_id == user_id)
        if active_only:
            query = query.where(UserFact.is_active == True)
        if category:
            query = query.where(UserFact.category == category)
        query = query.order_by(UserFact.category, UserFact.key)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, fact_id: str) -> Optional[UserFact]:
        result = await self.session.execute(select(UserFact).where(UserFact.id == fact_id))
        return result.scalar_one_or_none()

    async def create(self, user_id: str, category: str, key: str, value: str,
                     confidence: float = 0.8, source_message_id: Optional[str] = None,
                     source_summary: Optional[str] = None, expires_at: Optional[datetime] = None) -> UserFact:
        fact = UserFact(
            user_id=user_id, category=category, key=key, value=value,
            confidence=confidence, source_message_id=source_message_id,
            source_summary=source_summary, expires_at=expires_at,
        )
        self.session.add(fact)
        await self.session.commit()
        await self.session.refresh(fact)
        return fact

    async def update(self, fact_id: str, updates: dict) -> Optional[UserFact]:
        updates["updated_at"] = datetime.now(timezone.utc)
        await self.session.execute(
            update(UserFact).where(UserFact.id == fact_id).values(**updates)
        )
        await self.session.commit()
        return await self.get_by_id(fact_id)

    async def delete(self, fact_id: str) -> bool:
        result = await self.session.execute(
            update(UserFact).where(UserFact.id == fact_id).values(is_active=False, updated_at=datetime.now(timezone.utc))
        )
        await self.session.commit()
        return result.rowcount > 0

    async def hard_delete(self, fact_id: str) -> bool:
        result = await self.session.execute(delete(UserFact).where(UserFact.id == fact_id))
        await self.session.commit()
        return result.rowcount > 0

    async def find_existing(self, user_id: str, category: str, key: str) -> Optional[UserFact]:
        result = await self.session.execute(
            select(UserFact).where(
                UserFact.user_id == user_id,
                UserFact.category == category,
                UserFact.key == key,
                UserFact.is_active == True,
            )
        )
        return result.scalar_one_or_none()

    async def get_categories(self, user_id: str = "default_user") -> list[str]:
        result = await self.session.execute(
            select(UserFact.category).where(
                UserFact.user_id == user_id, UserFact.is_active == True
            ).distinct()
        )
        return [r[0] for r in result.all()]

    async def count(self, user_id: str = "default_user") -> int:
        result = await self.session.execute(
            select(func.count()).select_from(UserFact).where(
                UserFact.user_id == user_id, UserFact.is_active == True
            )
        )
        return result.scalar() or 0


class TaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, user_id: str = "default_user", status: Optional[str] = None,
                   priority: Optional[str] = None) -> list[Task]:
        query = select(Task).where(Task.user_id == user_id)
        if status:
            query = query.where(Task.status == status)
        if priority:
            query = query.where(Task.priority == priority)
        query = query.order_by(Task.created_at.desc())
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, task_id: str) -> Optional[Task]:
        result = await self.session.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    async def create(self, user_id: str, title: str, description: Optional[str] = None,
                     status: str = "open", priority: str = "medium",
                     due_date: Optional[datetime] = None,
                     source_message_id: Optional[str] = None,
                     source_summary: Optional[str] = None, tags: Optional[list[str]] = None) -> Task:
        task = Task(
            user_id=user_id, title=title, description=description,
            status=status, priority=priority, due_date=due_date,
            source_message_id=source_message_id,
            source_summary=source_summary, tags=tags,
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def update(self, task_id: str, updates: dict) -> Optional[Task]:
        updates["updated_at"] = datetime.now(timezone.utc)
        await self.session.execute(update(Task).where(Task.id == task_id).values(**updates))
        await self.session.commit()
        return await self.get_by_id(task_id)

    async def delete(self, task_id: str) -> bool:
        result = await self.session.execute(delete(Task).where(Task.id == task_id))
        await self.session.commit()
        return result.rowcount > 0

    async def count_by_status(self, user_id: str = "default_user") -> dict:
        result = await self.session.execute(
            select(Task.status, func.count()).where(Task.user_id == user_id).group_by(Task.status)
        )
        return {row[0]: row[1] for row in result.all()}


class EventRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, user_id: str = "default_user", from_date: Optional[datetime] = None,
                   to_date: Optional[datetime] = None) -> list[Event]:
        query = select(Event).where(Event.user_id == user_id)
        if from_date:
            query = query.where(Event.start_time >= from_date)
        if to_date:
            query = query.where(Event.start_time <= to_date)
        query = query.order_by(Event.start_time)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, event_id: str) -> Optional[Event]:
        result = await self.session.execute(select(Event).where(Event.id == event_id))
        return result.scalar_one_or_none()

    async def create(self, user_id: str, title: str, start_time: datetime,
                     end_time: Optional[datetime] = None, location: Optional[str] = None,
                     description: Optional[str] = None,
                     is_all_day: bool = False,
                     source_message_id: Optional[str] = None,
                     source_summary: Optional[str] = None) -> Event:
        event = Event(
            user_id=user_id, title=title, start_time=start_time, end_time=end_time,
            location=location, description=description, is_all_day=is_all_day,
            source_message_id=source_message_id, source_summary=source_summary,
        )
        self.session.add(event)
        await self.session.commit()
        await self.session.refresh(event)
        return event

    async def update(self, event_id: str, updates: dict) -> Optional[Event]:
        updates["updated_at"] = datetime.now(timezone.utc)
        await self.session.execute(update(Event).where(Event.id == event_id).values(**updates))
        await self.session.commit()
        return await self.get_by_id(event_id)

    async def delete(self, event_id: str) -> bool:
        result = await self.session.execute(delete(Event).where(Event.id == event_id))
        await self.session.commit()
        return result.rowcount > 0

    async def find_overlapping(
        self, start_time: datetime, end_time: Optional[datetime] = None,
        exclude_id: Optional[str] = None, user_id: str = "default_user",
    ) -> list[Event]:
        query = select(Event).where(
            Event.user_id == user_id,
            Event.start_time < (end_time or start_time),
            or_(Event.end_time > start_time, Event.end_time.is_(None)),
        )
        if exclude_id:
            query = query.where(Event.id != exclude_id)
        query = query.order_by(Event.start_time)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def count_upcoming(self, user_id: str = "default_user") -> int:
        result = await self.session.execute(
            select(func.count()).select_from(Event).where(
                Event.user_id == user_id, Event.start_time > datetime.now(timezone.utc)
            )
        )
        return result.scalar() or 0


class PreferenceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, user_id: str = "default_user", domain: Optional[str] = None) -> list[Preference]:
        query = select(Preference).where(Preference.user_id == user_id)
        if domain:
            query = query.where(Preference.domain == domain)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_by_id(self, pref_id: str) -> Optional[Preference]:
        result = await self.session.execute(select(Preference).where(Preference.id == pref_id))
        return result.scalar_one_or_none()

    async def set(self, user_id: str, domain: str, key: str, value: str,
                  source_message_id: Optional[str] = None) -> Preference:
        existing = await self.session.execute(
            select(Preference).where(
                Preference.user_id == user_id, Preference.domain == domain, Preference.key == key
            )
        )
        pref = existing.scalar_one_or_none()
        if pref:
            pref.value = value
            pref.updated_at = datetime.now(timezone.utc)
        else:
            pref = Preference(user_id=user_id, domain=domain, key=key, value=value,
                             source_message_id=source_message_id)
            self.session.add(pref)
        await self.session.commit()
        await self.session.refresh(pref)
        return pref

    async def delete(self, pref_id: str) -> bool:
        result = await self.session.execute(delete(Preference).where(Preference.id == pref_id))
        await self.session.commit()
        return result.rowcount > 0


class ExtractionLogRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log(self, source_message_id: str, extraction_type: str, extracted_data: str,
                  model_used: Optional[str] = None, tokens_used: Optional[int] = None,
                  duration_ms: Optional[int] = None) -> ExtractionLog:
        log = ExtractionLog(
            source_message_id=source_message_id, extraction_type=extraction_type,
            extracted_data=extracted_data, model_used=model_used,
            tokens_used=tokens_used, duration_ms=duration_ms,
        )
        self.session.add(log)
        await self.session.commit()
        return log
