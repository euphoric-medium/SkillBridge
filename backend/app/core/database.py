"""SQLAlchemy setup: the declarative Base, the engine and database sessions.

The engine is created lazily, on first use, so the app can start (and /health
can answer) before any database credentials exist.
"""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

# Predictable names for indexes and constraints (e.g. "uq_users_email"), so
# Alembic migrations can reliably find and change them later.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Parent class for every ORM model. Alembic reads Base.metadata."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class DatabaseNotConfiguredError(RuntimeError):
    pass


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if not url:
        raise DatabaseNotConfiguredError(
            "DATABASE_URL is not set. Add it to backend/.env (see .env.example)."
        )
    # pool_pre_ping checks a pooled connection is still alive before using it.
    # Sessions run in UTC, so every timestamp the API returns is UTC, whatever
    # the database server's own time zone is.
    return create_engine(url, pool_pre_ping=True, connect_args={"options": "-c timezone=UTC"})


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request, always closed afterwards.

    Usage in a route:  def endpoint(db: Session = Depends(get_db)): ...
    """
    session = _session_factory()()
    try:
        yield session
    finally:
        session.close()


# Shortcut for route parameters:  def endpoint(db: DbSession): ...
DbSession = Annotated[Session, Depends(get_db)]
