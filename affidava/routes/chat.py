"""Chat endpoint."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..auth import UserContext, require_user
from ..config import settings
from ..core import audit
from ..core.logger import app_logger, set_correlation_id
from ..rag.generator import GeneratorService
from ..rag.retriever import RetrieverService
from ..rag.schema import Citation


class ChatRequest(BaseModel):
    """Incoming chat request."""

    query: str = Field(..., description="User prompt")
    mode: str | None = Field(None, description="Optional mode flag")


class ChatResponse(BaseModel):
    """Response payload."""

    answer: str
    sources: list[Citation]
    disclosure: str
    usage: dict[str, Any] | None = None
    latency_ms: float | None = None
    provider: str | None = None
    model: str | None = None
    prompt: dict[str, Any] | None = None
    guard: str | None = None


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest, user: UserContext = Depends(require_user())  # noqa: B008
) -> ChatResponse:
    """RAG-enabled chat endpoint."""
    set_correlation_id(request.query[:8])
    retriever = RetrieverService()
    generator = GeneratorService()
    start = time.perf_counter()
    chunks = await retriever.retrieve(request.query)
    payload = await generator.generate(request.query, chunks)
    total_latency = (time.perf_counter() - start) * 1000
    app_logger.info("chat_completion", extra={"mode": request.mode or "default"})

    usage = payload.get("usage") or {}
    tokens_in = usage.get("prompt_tokens") or usage.get("input_tokens")
    tokens_out = usage.get("completion_tokens") or usage.get("output_tokens")
    audit.record_event(
        api_key=user.subject,
        endpoint="/chat",
        latency_ms=total_latency,
        provider=payload.get("provider"),
        model=payload.get("model"),
        tokens_in=int(tokens_in) if tokens_in is not None else None,
        tokens_out=int(tokens_out) if tokens_out is not None else None,
        top_k=settings.top_k,
        sources=[source["doc_id"] for source in payload.get("sources", [])],
        query=request.query,
        response_guard=payload.get("guard"),
        extra={"mode": request.mode or "default", "prompt": payload.get("prompt")},
    )

    return ChatResponse(**payload)
