"""Chat endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ..core.auth import get_auth_dependency
from ..core.logger import app_logger, set_correlation_id
from ..rag.generator import GeneratorService
from ..rag.retriever import RetrieverService


class ChatRequest(BaseModel):
    """Incoming chat request."""

    query: str = Field(..., description="User prompt")
    mode: str | None = Field(None, description="Optional mode flag")


class ChatResponse(BaseModel):
    """Response payload."""

    answer: str
    sources: list[dict[str, Any]]
    usage: dict[str, Any] | None = None
    latency_ms: float | None = None


router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[get_auth_dependency()])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """RAG-enabled chat endpoint."""
    set_correlation_id(request.query[:8])
    retriever = RetrieverService()
    generator = GeneratorService()
    chunks = await retriever.retrieve(request.query)
    payload = await generator.generate(request.query, chunks)
    app_logger.info("chat_completion", extra={"mode": request.mode or "default"})
    return ChatResponse(**payload)
