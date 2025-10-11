"""Document indexing service."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Iterable

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.logger import app_logger
from ..db.models import DocumentChunk
from ..db.session import get_sessionmaker
from .schema import SourceDocument


def chunk_text(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    """Yield overlapping chunks from text."""
    if not text:
        return []
    tokens = text.split()
    step = max(size - overlap, 1)
    chunks: list[str] = []
    for idx in range(0, len(tokens), step):
        chunk_tokens = tokens[idx : idx + size]
        if chunk_tokens:
            chunks.append(" ".join(chunk_tokens))
    return chunks


def fake_embedding(text: str, dims: int = 768) -> list[float]:
    """Generate a deterministic pseudo-embedding."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = [b / 255 for b in digest]
    # Repeat to reach dims
    repeats = (dims + len(values) - 1) // len(values)
    full = (values * repeats)[:dims]
    return full


class IndexService:
    """Handle document indexing operations."""

    def __init__(self) -> None:
        self._sessionmaker = get_sessionmaker()

    async def index_documents(self, documents: Iterable[SourceDocument]) -> None:
        """Index the supplied documents."""
        docs = list(documents)
        async with self._sessionmaker() as session:
            for document in docs:
                await self._index_document(session, document)
            await session.commit()
            app_logger.info("indexed_documents", extra={"count": len(docs)})

    async def _index_document(self, session: AsyncSession, document: SourceDocument) -> None:
        """Persist a single document's chunks."""
        chunks = chunk_text(document.text)
        await session.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == str(document.path))
        )
        base_metadata = dict(document.metadata)
        doc_id = str(base_metadata.get("doc_id") or document.path)
        source_title = base_metadata.get("source_title") or Path(doc_id).stem
        url_or_doc_id = base_metadata.get("url_or_doc_id") or doc_id
        pinpoint_prefix = base_metadata.get("pinpoint_prefix", "para")
        for idx, chunk in enumerate(chunks):
            embedding = fake_embedding(chunk)
            metadata = {
                "doc_id": doc_id,
                "source": doc_id,
                "source_title": source_title,
                "pinpoint": f"{pinpoint_prefix} {idx + 1}",
                "url_or_doc_id": url_or_doc_id,
                "quote_span": " ".join(chunk.split())[:200],
                "chunk": idx,
            }
            session.add(
                DocumentChunk(
                    document_id=str(document.path),
                    content=chunk,
                    embedding=embedding,
                    metadata=metadata,
                )
            )

    async def close(self) -> None:
        """Placeholder for compatibility."""
        return None
