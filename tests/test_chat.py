from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from affidava.app import app
from affidava.rag.generator import GeneratorService
from affidava.routes import chat as chat_module

client = TestClient(app)


async def fake_retrieve(self, query: str, top_k: int | None = None):
    return [SimpleNamespace(metadata={"doc_id": "doc1"}, content="context")]


async def fake_generate(self, query: str, chunks):
    return {
        "answer": "Test answer",
        "sources": [
            {
                "doc_id": "doc1",
                "source_title": "Doc 1",
                "pinpoint": "para 1",
                "quote_span": "excerpt",
                "url_or_doc_id": "doc1",
            }
        ],
        "disclosure": "AI-generated draft – review before client use.",
        "usage": {"prompt_tokens": 5, "completion_tokens": 7},
        "latency_ms": 1.0,
        "provider": "ollama",
        "model": "test-model",
        "prompt": {"name": "legal_drafting.v1", "version": "v1"},
    }


@pytest.mark.asyncio
async def test_generator_guard_no_sources():
    service = GeneratorService()
    result = await service.generate("question", [])
    assert result["guard"] == "NO_SOURCES"
    assert result["sources"] == []
    assert "Insufficient" in result["answer"]


def test_chat_returns_answer(monkeypatch):
    monkeypatch.setattr(chat_module.RetrieverService, "retrieve", fake_retrieve)
    monkeypatch.setattr(chat_module.GeneratorService, "generate", fake_generate)
    monkeypatch.setattr(chat_module.audit, "record_event", lambda **_: None)
    response = client.post(
        "/chat",
        json={"query": "Hello"},
        headers={"X-API-KEY": "dev-affidava-key"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["answer"].startswith("Test answer")
    assert data["sources"][0]["doc_id"] == "doc1"
    assert data["disclosure"].startswith("AI-generated draft")
