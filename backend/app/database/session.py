"""Engine/session factories and the get_db dependency.

SQLite (local dev/tests) and PostgreSQL (production) share this code path;
dialect-specific handling is confined to engine construction here.
"""

from collections.abc import Generator

from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import QueuePool

from app.core.logging import get_logger

logger = get_logger(__name__)


def make_engine(database_url: str, echo: bool = False) -> Engine:
    kwargs: dict = {"echo": echo, "pool_pre_ping": True, "future": True}
    if database_url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        kwargs.pop("poolclass", None)
    elif database_url.startswith("postgresql"):
        kwargs["poolclass"] = QueuePool
        kwargs.setdefault("pool_size", 5)
        kwargs.setdefault("max_overflow", 10)
    return create_engine(database_url, **kwargs)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db(request: Request) -> Generator[Session, None, None]:
    """FastAPI dependency: one session per request, rollback on error."""
    factory: sessionmaker[Session] = request.app.state.session_factory
    session = factory()
    try:
        yield session
    except Exception:
        session.rollback()
        logger.exception("Database session error; rolled back")
        raise
    finally:
        session.close()
