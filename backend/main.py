from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from backend.config import AppConfig, validate_config
from backend.database import init_db
from backend.exceptions import AppException
from backend.middleware.cors import setup_cors
from backend.middleware.logging_middleware import LoggingMiddleware
from backend.middleware.error_handler import app_exception_handler, generic_exception_handler
from backend.utils.logger import setup_logging, get_logger

logger = get_logger(__name__)

scheduler = None

# ── scheduler job functions (module-level for pickle serialization) ──


async def _check_email_job(config: AppConfig):
    from backend.core.email_service import EmailService
    from backend.repositories.email_repo import EmailRepository
    from backend.core.notifications import notify_all
    from backend.database import get_session_maker
    session_maker = get_session_maker(config)
    async with session_maker() as session:
        service = EmailService(config)
        repo = EmailRepository(session)
        try:
            results = await service.check_and_classify(repo)
            for r in results:
                if r.get("classification") == "urgent":
                    await notify_all({
                        "title": f"Urgent: {r.get('subject', 'No subject')[:60]}",
                        "body": f"From: {r.get('from_name') or r.get('from_address')}",
                        "category": "email",
                        "priority": 1,
                    })
                elif r.get("classification") == "important":
                    await notify_all({
                        "title": f"Important: {r.get('subject', 'No subject')[:60]}",
                        "body": f"From: {r.get('from_name') or r.get('from_address')}",
                        "category": "email",
                        "priority": 2,
                    })
        except Exception as e:
            get_logger(__name__).warning("email_check_job_failed", error=str(e))


async def _check_calendar_reminders(config: AppConfig):
    from backend.core.calendar_service import CalendarService
    from backend.repositories.memory_repo import EventRepository
    from backend.core.notifications import notify_all
    from backend.database import get_session_maker
    from datetime import datetime, timezone
    session_maker = get_session_maker(config)
    async with session_maker() as session:
        try:
            repo = EventRepository(session)
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            events = await repo.list(user_id="default_user", from_date=today, to_date=today)
            service = CalendarService(config)
            alerts = await service.check_upcoming_reminders([
                {"id": e.id, "title": e.title, "start_time": e.start_time, "reminder_sent": e.reminder_sent}
                for e in events
            ])
            for a in alerts:
                await notify_all({
                    "title": f"{a['type']} reminder: {a['title']}",
                    "body": f"Event starting at {a.get('start_time', '')}",
                    "category": "calendar",
                    "priority": 1,
                })
                await repo.update(a["event_id"], {"reminder_sent": True})
        except Exception as e:
            get_logger(__name__).warning("calendar_reminder_job_failed", error=str(e))


async def _create_default_admin(config: AppConfig):
    from backend.core.auth import AuthService
    from backend.database import get_session_maker
    from sqlalchemy import select
    from backend.models.user import User
    session_maker = get_session_maker(config)
    async with session_maker() as session:
        try:
            auth = AuthService(config)
            result = await session.execute(select(User).where(User.role == "admin"))
            if not result.scalar_one_or_none():
                await auth.create_user(session, "admin", "admin123", role="admin", display_name="Admin")
                get_logger(__name__).info("default_admin_created")
        except Exception as e:
            get_logger(__name__).warning("default_admin_creation_failed", error=str(e))


@asynccontextmanager
async def lifespan(app: FastAPI):
    global scheduler
    config = AppConfig()
    setup_logging(config)
    warnings = validate_config(config)
    for w in warnings:
        logger.warning("config_warning", message=w)

    await init_db(config)
    logger.info("database_initialized")

    from backend.core.scheduler import create_scheduler
    from backend.models.notifications import Notification
    from backend.models.email import EmailMessage
    from backend.models.rules import Rule
    from backend.models.user import User, Session, AuditLog
    from backend.database import get_engine

    async with get_engine(config).begin() as conn:
        await conn.run_sync(Notification.__table__.create, checkfirst=True)
        await conn.run_sync(EmailMessage.__table__.create, checkfirst=True)
        await conn.run_sync(Rule.__table__.create, checkfirst=True)
        await conn.run_sync(User.__table__.create, checkfirst=True)
        await conn.run_sync(Session.__table__.create, checkfirst=True)
        await conn.run_sync(AuditLog.__table__.create, checkfirst=True)

    scheduler = create_scheduler(config)

    if config.EMAIL_IMAP_USER and config.EMAIL_IMAP_PASSWORD:
        scheduler.add_job(
            _check_email_job,
            args=[config],
            trigger="interval",
            minutes=config.EMAIL_CHECK_INTERVAL_MINUTES,
            id="check_email",
            replace_existing=True,
        )
        logger.info("email_check_job_registered", interval_minutes=config.EMAIL_CHECK_INTERVAL_MINUTES)

    scheduler.add_job(
        _check_calendar_reminders,
        args=[config],
        trigger="interval", minutes=5,
        id="check_calendar_reminders",
        replace_existing=True,
    )

    await _create_default_admin(config)

    scheduler.start()
    logger.info("scheduler_started")

    logger.info("startup_complete", app=config.APP_NAME, version=config.APP_VERSION)
    yield

    if scheduler:
        scheduler.shutdown(wait=False)
    logger.info("shutdown_complete")


def create_app() -> FastAPI:
    config = AppConfig()

    app = FastAPI(
        title=config.APP_NAME,
        version=config.APP_VERSION,
        lifespan=lifespan,
    )

    setup_cors(app, config)
    app.add_middleware(LoggingMiddleware)
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    from backend.api.routes.health import router as health_router
    from backend.api.routes.models import router as models_router
    from backend.api.routes.chat import router as chat_router
    from backend.api.routes.conversations import router as conv_router
    from backend.api.routes.memory import router as memory_router
    from backend.api.routes.media import router as media_router
    from backend.api.routes.notifications import router as notif_router
    from backend.api.routes.email import router as email_router
    from backend.api.routes.calendar import router as calendar_router
    from backend.api.routes.rules import router as rules_router
    from backend.api.routes.auth import router as auth_router
    from backend.api.routes.skills import router as skills_router
    from backend.api.routes.rag import router as rag_router

    app.include_router(health_router)
    app.include_router(models_router)
    app.include_router(chat_router)
    app.include_router(conv_router)
    app.include_router(memory_router)
    app.include_router(media_router)
    app.include_router(notif_router)
    app.include_router(email_router)
    app.include_router(calendar_router)
    app.include_router(rules_router)
    app.include_router(auth_router)
    app.include_router(skills_router)
    app.include_router(rag_router)

    from backend.core.notifications import manager

    @app.websocket("/api/ws")
    async def websocket_endpoint(ws: WebSocket):
        await manager.connect(ws)
        try:
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            manager.disconnect(ws)
        except Exception:
            manager.disconnect(ws)

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    config = AppConfig()
    uvicorn.run(
        "backend.main:app",
        host=config.HOST,
        port=config.PORT,
        reload=config.DEBUG,
    )
