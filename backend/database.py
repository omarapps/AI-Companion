from __future__ import annotations

from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from backend.config import AppConfig


class Base(DeclarativeBase):
    pass


_engine = None
_async_session_maker = None


def get_db_path(config: AppConfig) -> str:
    db_dir = Path(config.DATA_DIR) / "db"
    db_dir.mkdir(parents=True, exist_ok=True)
    return str(db_dir / "companion.db")


def get_engine(config: AppConfig):
    global _engine
    if _engine is None:
        db_path = get_db_path(config)
        _engine = create_async_engine(
            f"sqlite+aiosqlite:///{db_path}",
            echo=config.DEBUG,
            connect_args={"check_same_thread": False},
        )
    return _engine


def get_session_maker(config: AppConfig):
    global _async_session_maker
    if _async_session_maker is None:
        engine = get_engine(config)
        _async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    return _async_session_maker


async def init_db(config: AppConfig):
    engine = get_engine(config)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    from backend.config import AppConfig
    config = AppConfig()
    maker = get_session_maker(config)
    async with maker() as session:
        yield session
