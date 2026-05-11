from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.repositories.notification_repo import NotificationRepository

router = APIRouter()


@router.get("/api/notifications")
async def list_notifications(session: AsyncSession = Depends(get_session)):
    repo = NotificationRepository(session)
    notifs = await repo.list()
    unread = await repo.count_unread()
    return {
        "notifications": [
            {
                "id": n.id,
                "title": n.title,
                "body": n.body,
                "category": n.category,
                "priority": n.priority,
                "dismissed": n.dismissed,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in notifs
        ],
        "unread": unread,
    }


@router.post("/api/notifications/{notification_id}/dismiss")
async def dismiss_notification(notification_id: str, session: AsyncSession = Depends(get_session)):
    repo = NotificationRepository(session)
    ok = await repo.dismiss(notification_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"dismissed": True}


@router.post("/api/notifications/dismiss-all")
async def dismiss_all(session: AsyncSession = Depends(get_session)):
    repo = NotificationRepository(session)
    count = await repo.dismiss_all()
    return {"dismissed": count}
