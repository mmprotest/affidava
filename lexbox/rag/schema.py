"""RAG schema definitions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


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
