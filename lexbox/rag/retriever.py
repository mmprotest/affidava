"""Retrieve document chunks."""

from __future__ import annotations

from sqlalchemy import Select, select

from ..core.config import settings
from ..db.models import DocumentChunk
from ..db.session import get_sessionmaker


class RetrieverService:
    """Retrieve relevant chunks for a query."""

    def __init__(self) -> None:
        self._sessionmaker = get_sessionmaker()

    async def retrieve(self, query: str, top_k: int | None = None) -> list[DocumentChunk]:
        """Retrieve matching document chunks."""
        limit = top_k or settings.top_k
        async with self._sessionmaker() as session:
            stmt: Select[tuple[DocumentChunk]] = (
                select(DocumentChunk)
                .where(DocumentChunk.content.ilike(f"%{query}%"))
                .limit(limit)
            )
            result = await session.execute(stmt)
            rows = result.scalars().all()
            if rows:
                return rows
            fallback_stmt: Select[tuple[DocumentChunk]] = (
                select(DocumentChunk).order_by(DocumentChunk.id.desc()).limit(limit)
            )
            fallback = await session.execute(fallback_stmt)
            return fallback.scalars().all()
