"""Database models."""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, Column, Integer, String, Text

try:
    from sqlalchemy.dialects.postgresql import VECTOR
except ImportError:  # pragma: no cover - optional dependency for tests
    from sqlalchemy.types import UserDefinedType

    class VECTOR(UserDefinedType):
        """Fallback VECTOR type when pgvector dialect is unavailable."""

        def __init__(self, dimension: int) -> None:
            self.dimension = dimension

        def get_col_spec(self, **_: object) -> str:
            return f"VECTOR({self.dimension})"

from .base import Base


class DocumentChunk(Base):
    """Persisted document chunks with embeddings."""

    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(VECTOR(768))
    metadata_json = Column("metadata", JSON, nullable=False, default=dict)


def _get_metadata(instance: DocumentChunk) -> dict[str, Any]:
    return dict(instance.metadata_json or {})


def _set_metadata(instance: DocumentChunk, value: dict[str, Any]) -> None:
    instance.metadata_json = value or {}


DocumentChunk.metadata = property(_get_metadata, _set_metadata)  # type: ignore[attr-defined]
