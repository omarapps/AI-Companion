from __future__ import annotations

from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore

from backend.config import AppConfig


def create_scheduler(config: AppConfig) -> AsyncIOScheduler:
    db_dir = Path(config.DATA_DIR) / "db"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = db_dir / "scheduler.db"

    job_store = SQLAlchemyJobStore(url=f"sqlite:///{db_path}")
    scheduler = AsyncIOScheduler(jobstores={"default": job_store})

    return scheduler
