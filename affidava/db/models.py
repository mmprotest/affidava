"""Database models."""

from __future__ import annotations

from sqlalchemy import JSON, Column, Integer, String, Text
from sqlalchemy.dialects.postgresql import VECTOR

from .base import Base


class DocumentChunk(Base):
    """Persisted document chunks with embeddings."""

    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(VECTOR(768))
    metadata = Column(JSON, nullable=False, default=dict)
