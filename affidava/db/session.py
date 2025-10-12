"""Database session management."""

from __future__ import annotations

from typing import AsyncIterator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ..core.config import settings

_engine: AsyncEngine | None = None
_Session: async_sessionmaker[AsyncSession] | None = None


def get_engine(database_url: str | None = None) -> AsyncEngine:
    """Return a singleton async engine."""
    global _engine
    if _engine is None:
        url = database_url or settings.database_url
        _engine = create_async_engine(url, echo=False, future=True)
    return _engine


def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    """Return async session factory."""
    global _Session
    if _Session is None:
        _Session = async_sessionmaker(get_engine(), expire_on_commit=False)
    return _Session


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency providing a session."""
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        yield session
