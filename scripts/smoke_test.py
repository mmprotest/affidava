"""Run an end-to-end smoke test using the local application stack."""

from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import AsyncIterator, Sequence

from fastapi.testclient import TestClient

# Environment variables must be set before importing the application settings
os.environ.setdefault("ENVIRONMENT", "dev")
os.environ.setdefault("AUTH_MODE", "apikey")
os.environ.setdefault("API_KEY", "dev-affidava-key")

from affidava.app import app  # noqa: E402  (import after env configuration)
from affidava.config import settings  # noqa: E402
from affidava.llm import client as llm_client  # noqa: E402
from affidava.llm.providers.base import BaseLLMProvider, LLMResponse  # noqa: E402
from affidava.routes import chat as chat_module  # noqa: E402


class _StubProvider(BaseLLMProvider):
    """Deterministic LLM stub used for smoke testing."""

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        _ = (messages, temperature, max_tokens)
        return LLMResponse(
            text="Stub answer citing reference [1] based on retrieved context.",
            usage={"total_tokens": 42},
            latency_ms=5.0,
        )


def _load_chunks() -> list[SimpleNamespace]:
    sample_dir = Path("sample_docs")
    chunks: list[SimpleNamespace] = []
    for path in sorted(sample_dir.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        metadata = {
            "doc_id": path.stem,
            "source": path.stem,
            "source_title": path.stem.replace("_", " ").title(),
            "pinpoint": "para 1",
            "url_or_doc_id": path.stem,
            "quote_span": text.strip().replace("\n", " ")[:200],
        }
        chunks.append(SimpleNamespace(document_id=path.stem, content=text, metadata=metadata))
    return chunks


def _score(query: str, content: str) -> int:
    query_terms = [term.lower() for term in query.split() if term.strip()]
    content_lower = content.lower()
    return sum(1 for term in query_terms if term in content_lower)


class _StubRetriever:
    """Retriever replacement that operates on in-memory sample documents."""

    def __init__(self) -> None:
        self._chunks = _load_chunks()

    async def retrieve(self, query: str, top_k: int | None = None) -> Sequence[SimpleNamespace]:
        limit = top_k or settings.top_k
        ranked = sorted(
            self._chunks,
            key=lambda chunk: _score(query, chunk.content),
            reverse=True,
        )
        return [chunk for chunk in ranked[:limit] if chunk]


@asynccontextmanager
async def _patched_environment() -> AsyncIterator[None]:
    stub_provider = _StubProvider()
    llm_client.clear_provider_cache()
    original_get_provider = llm_client.get_llm_provider
    original_retriever = chat_module.RetrieverService

    def _get_stub_provider() -> BaseLLMProvider:
        return stub_provider

    llm_client.get_llm_provider = _get_stub_provider  # type: ignore[assignment]
    chat_module.RetrieverService = _StubRetriever  # type: ignore[assignment]
    try:
        yield
    finally:
        chat_module.RetrieverService = original_retriever  # type: ignore[assignment]
        llm_client.get_llm_provider = original_get_provider  # type: ignore[assignment]
        llm_client.clear_provider_cache()


async def _run_chat_smoke_test() -> None:
    async with _patched_environment():
        with TestClient(app) as client:
            response = client.post(
                "/chat",
                headers={
                    "X-API-KEY": settings.api_key,
                    "Content-Type": "application/json",
                },
                json={"query": "Summarise the supplier payment obligations"},
            )
            response.raise_for_status()
            payload = response.json()
            sources = payload.get("sources", [])
            if not sources:
                raise RuntimeError("Smoke test failed: expected at least one citation source")
            print("Smoke test succeeded", payload["disclosure"], f"sources={len(sources)}")


def main() -> None:
    asyncio.run(_run_chat_smoke_test())


if __name__ == "__main__":
    main()
