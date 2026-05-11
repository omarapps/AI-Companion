from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.calendar_service import CalendarService
from backend.database import get_session
from backend.repositories.memory_repo import EventRepository

router = APIRouter()


@router.get("/api/calendar/events")
async def list_events(
    from_date: str = Query(default=None),
    to_date: str = Query(default=None),
    limit: int = Query(default=50, le=200),
    session: AsyncSession = Depends(get_session),
):
    repo = EventRepository(session)
    events = await repo.list(user_id="default_user", from_date=from_date, to_date=to_date)
    return {
        "events": [
            {
                "id": e.id,
                "title": e.title,
                "description": e.description,
                "start_time": e.start_time.isoformat() if e.start_time else None,
                "end_time": e.end_time.isoformat() if e.end_time else None,
                "is_all_day": e.is_all_day,
                "location": e.location,
            }
            for e in events[-limit:]
        ],
        "total": len(events),
    }


@router.post("/api/calendar/events")
async def create_event(body: dict, session: AsyncSession = Depends(get_session)):
    repo = EventRepository(session)
    service = CalendarService()

    if "message" in body:
        parsed = await service.parse_natural_language_event(body["message"])
        if not parsed:
            raise HTTPException(status_code=422, detail="Could not parse event from message")
        event_data = parsed
    else:
        event_data = body

    from datetime import datetime as dt
    start = event_data.get("start_time")
    if start and isinstance(start, str):
        start = dt.fromisoformat(start.replace("Z", "+00:00"))
    end = event_data.get("end_time")
    if end and isinstance(end, str):
        end = dt.fromisoformat(end.replace("Z", "+00:00"))

    if not event_data.get("title"):
        raise HTTPException(status_code=422, detail="Event title is required")
    if not start:
        raise HTTPException(status_code=422, detail="Event start_time is required")
    if end and end <= start:
        raise HTTPException(status_code=422, detail="end_time must be after start_time")

    conflicts = await repo.find_overlapping(start, end, user_id="default_user")

    event = await repo.create(
        user_id="default_user",
        title=event_data.get("title", "Untitled"),
        description=event_data.get("description", ""),
        start_time=start,
        end_time=end,
        is_all_day=event_data.get("is_all_day", False),
        location=event_data.get("location", ""),
    )

    result = {
        "id": event.id,
        "title": event.title,
        "start_time": event.start_time.isoformat() if event.start_time else None,
        "end_time": event.end_time.isoformat() if event.end_time else None,
        "message": f"Created event: {event.title}",
    }
    if conflicts:
        result["conflicts"] = [
            {
                "id": c.id,
                "title": c.title,
                "start_time": c.start_time.isoformat() if c.start_time else None,
                "end_time": c.end_time.isoformat() if c.end_time else None,
            }
            for c in conflicts
        ]
    return result


@router.delete("/api/calendar/events/{event_id}")
async def delete_event(event_id: str, session: AsyncSession = Depends(get_session)):
    repo = EventRepository(session)
    ok = await repo.delete(event_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Event not found")
    return {"deleted": True}


@router.get("/api/calendar/today")
async def today_events(session: AsyncSession = Depends(get_session)):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    repo = EventRepository(session)
    events = await repo.list(user_id="default_user", from_date=today, to_date=today)
    service = CalendarService()
    summary = await service.get_day_summary([
        {
            "id": e.id,
            "title": e.title,
            "start_time": e.start_time.isoformat() if e.start_time else None,
            "location": e.location,
        }
        for e in events
    ])
    return {
        "summary": summary,
        "events": [
            {
                "id": e.id,
                "title": e.title,
                "start_time": e.start_time.isoformat() if e.start_time else None,
                "end_time": e.end_time.isoformat() if e.end_time else None,
                "location": e.location,
            }
            for e in events
        ],
    }
