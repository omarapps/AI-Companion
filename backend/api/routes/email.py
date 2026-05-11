from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.email_service import EmailService
from backend.database import get_session
from backend.repositories.email_repo import EmailRepository

router = APIRouter()


@router.get("/api/email")
async def list_emails(
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    classification: str = Query(default=None),
    is_read: bool = Query(default=None),
    session: AsyncSession = Depends(get_session),
):
    repo = EmailRepository(session)
    emails = await repo.list(
        limit=limit, offset=offset,
        classification=classification, is_read=is_read,
    )
    unread = await repo.count_unread()
    return {
        "emails": [
            {
                "id": e.id,
                "from_address": e.from_address,
                "from_name": e.from_name,
                "subject": e.subject,
                "body_preview": (e.body_text or "")[:200],
                "classification": e.classification,
                "summary": e.summary,
                "is_read": e.is_read,
                "received_at": e.received_at.isoformat() if e.received_at else None,
            }
            for e in emails
        ],
        "total": len(emails),
        "unread": unread,
    }


@router.get("/api/email/{email_id}")
async def get_email(email_id: str, session: AsyncSession = Depends(get_session)):
    repo = EmailRepository(session)
    email = await repo.get_by_id(email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    await repo.mark_read(email_id)
    return {
        "id": email.id,
        "message_id": email.message_id,
        "thread_id": email.thread_id,
        "from_address": email.from_address,
        "from_name": email.from_name,
        "to_addresses": email.to_addresses,
        "subject": email.subject,
        "body_text": email.body_text,
        "body_html": email.body_html,
        "classification": email.classification,
        "summary": email.summary,
        "is_read": True,
        "received_at": email.received_at.isoformat() if email.received_at else None,
        "fetched_at": email.fetched_at.isoformat() if email.fetched_at else None,
    }


@router.post("/api/email/fetch")
async def fetch_emails(session: AsyncSession = Depends(get_session)):
    service = EmailService()
    repo = EmailRepository(session)
    results = await service.check_and_classify(repo)
    return {"fetched": len(results), "emails": results}


@router.post("/api/email/{email_id}/read")
async def mark_read(email_id: str, session: AsyncSession = Depends(get_session)):
    repo = EmailRepository(session)
    email = await repo.mark_read(email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    return {"marked_read": True}


@router.post("/api/email/{email_id}/summarize")
async def summarize_email(email_id: str, session: AsyncSession = Depends(get_session)):
    repo = EmailRepository(session)
    email = await repo.get_by_id(email_id)
    if not email:
        raise HTTPException(status_code=404, detail="Email not found")
    service = EmailService()
    summary = await service.summarize_email(email.from_address, email.subject or "", email.body_text or "")
    await repo.update(email_id, summary=summary)
    return {"summary": summary}
