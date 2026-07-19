"""Database connection and session management for PostgreSQL."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import config
from app.logger import get_logger

logger = get_logger(__name__)

_engine: Engine | None = None
_SessionFactory: sessionmaker | None = None


def get_engine() -> Engine:
    """Return (or create) the SQLAlchemy engine singleton."""
    global _engine
    if _engine is None:
        logger.info(
            "Creating database engine: {}@{}:{}/{}",
            config.database.username,
            config.database.host,
            config.database.port,
            config.database.database,
        )
        _engine = create_engine(
            config.database.connection_string,
            pool_size=config.database.pool_min_size,
            max_overflow=config.database.pool_max_size - config.database.pool_min_size,
            pool_timeout=config.database.pool_timeout,
            pool_pre_ping=True,
            echo=config.debug,
        )
    return _engine


def get_session_factory() -> sessionmaker:
    """Return (or create) the session factory singleton."""
    global _SessionFactory
    if _SessionFactory is None:
        _SessionFactory = sessionmaker(bind=get_engine())
    return _SessionFactory


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Context manager yielding a SQLAlchemy session (auto-commit/rollback)."""
    factory = get_session_factory()
    session: Session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("Database session rolled back due to error")
        raise
    finally:
        session.close()


def dispose_engine() -> None:
    """Dispose of the database engine (for clean shutdown)."""
    global _engine, _SessionFactory
    if _engine is not None:
        _engine.dispose()
        _engine = None
        _SessionFactory = None
        logger.info("Database engine disposed")
