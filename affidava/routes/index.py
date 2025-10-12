"""Index management endpoints."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile

from ..auth import require_user
from ..core.logger import app_logger
from ..rag.indexer import IndexService
from ..rag.loader import load_document
from ..rag.schema import SourceDocument

router = APIRouter(
    prefix="/index",
    tags=["index"],
    dependencies=[Depends(require_user())],
)


@router.post("/files", summary="Upload and index documents")
async def upload_files(files: Annotated[list[UploadFile], File(...)]) -> dict[str, int]:
    """Upload files and add them to the RAG index."""
    index_service = IndexService()
    documents = []
    for upload in files:
        suffix = Path(upload.filename or "").suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await upload.read()
            tmp.write(content)
            tmp_path = Path(tmp.name)
        document = await load_document(tmp_path)
        metadata = dict(document.metadata)
        metadata["source_name"] = upload.filename
        stored = SourceDocument(path=Path(upload.filename or tmp_path.name), text=document.text, metadata=metadata)
        documents.append(stored)
        tmp_path.unlink(missing_ok=True)
    await index_service.index_documents(documents)
    await index_service.close()
    app_logger.info("indexed_upload", extra={"count": len(documents)})
    return {"indexed": len(documents)}


@router.get("/status", summary="Index status")
async def index_status() -> dict[str, str]:
    """Return a placeholder index status."""
    return {"status": "ready"}
