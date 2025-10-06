"""Document loading utilities."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Iterable

from PyPDF2 import PdfReader
from docx import Document as DocxDocument

from .schema import SourceDocument


async def load_text_file(path: Path) -> str:
    """Load text from a plain text file."""
    return await asyncio.to_thread(path.read_text, encoding="utf-8")


async def load_pdf_file(path: Path) -> str:
    """Extract text from a PDF file."""
    def _read() -> str:
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    return await asyncio.to_thread(_read)


async def load_docx_file(path: Path) -> str:
    """Extract text from a DOCX file."""
    def _read() -> str:
        doc = DocxDocument(str(path))
        return "\n".join(paragraph.text for paragraph in doc.paragraphs)

    return await asyncio.to_thread(_read)


async def load_document(path: Path) -> SourceDocument:
    """Load a single document and return its content."""
    suffix = path.suffix.lower()
    if suffix == ".txt":
        text = await load_text_file(path)
    elif suffix == ".pdf":
        text = await load_pdf_file(path)
    elif suffix == ".docx":
        text = await load_docx_file(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
    title = path.stem.replace("_", " ").strip().title()
    metadata = {
        "doc_id": str(path),
        "source_title": title or path.stem,
        "url_or_doc_id": str(path),
        "pinpoint_prefix": "para",
    }
    return SourceDocument(path=path, text=text, metadata=metadata)


async def load_documents_from_directory(directory: Path) -> list[SourceDocument]:
    """Load all supported documents from a directory."""
    paths: Iterable[Path] = directory.glob("**/*")
    tasks = [load_document(path) for path in paths if path.is_file()]
    return await asyncio.gather(*tasks)
