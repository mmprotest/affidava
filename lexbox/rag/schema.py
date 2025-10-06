"""RAG schema definitions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


@dataclass
class DocumentChunk:
    """A chunk of a document."""

    document_id: str
    content: str
    metadata: dict[str, Any]


@dataclass
class SourceDocument:
    """Original source document."""

    path: Path
    text: str
    metadata: dict[str, Any]


class Citation(BaseModel):
    """Structured citation returned to clients."""

    doc_id: str = Field(..., description="Internal or external document identifier")
    source_title: str = Field(..., description="Human-friendly title")
    pinpoint: str = Field(..., description="Specific location within the source")
    quote_span: str = Field(..., description="Quoted supporting text, max 200 characters")
    url_or_doc_id: str = Field(..., description="Resolvable link or identifier")
