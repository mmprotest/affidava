from types import SimpleNamespace

from fastapi.testclient import TestClient

from lexbox.app import app
from lexbox.routes import chat as chat_module

client = TestClient(app)


async def fake_retrieve(self, query: str, top_k: int | None = None):
    return [SimpleNamespace(metadata={"source": "doc1"}, content="context")]


async def fake_generate(self, query: str, chunks):
    return {
        "answer": "Test answer\n\nAI-generated draft – review before client use.",
        "sources": [{"source": "doc1"}],
        "usage": {"total_tokens": 10},
        "latency_ms": 1.0,
    }


def test_chat_returns_answer(monkeypatch):
    monkeypatch.setattr(chat_module.RetrieverService, "retrieve", fake_retrieve)
    monkeypatch.setattr(chat_module.GeneratorService, "generate", fake_generate)
    response = client.post(
        "/chat",
        json={"query": "Hello"},
        headers={"X-API-KEY": "dev-lexbox-key"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["answer"].startswith("Test answer")
    assert data["sources"] == [{"source": "doc1"}]
