"""Database health probe. Never leaks connection strings/credentials."""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.core.logging import get_logger

logger = get_logger(__name__)


class SqlDatabaseHealthChecker:
    def __init__(self, session_factory: sessionmaker) -> None:
        self._factory = session_factory

    def check(self) -> bool:
        try:
            with self._factory() as session:
                session.execute(text("SELECT 1"))
            return True
        except SQLAlchemyError as exc:
            # Log type only — exception text can embed hosts/URLs.
            logger.warning("Database health check failed: %s", type(exc).__name__)
            return False
        except Exception as exc:  # defensive: health probe must not raise
            logger.warning("Database health check unexpected failure: %s", type(exc).__name__)
            return False
