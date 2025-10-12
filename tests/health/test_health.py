from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport
from httpx import AsyncClient as HTTPXAsyncClient

from affidava.app import app
from affidava.routes import health as health_module


@pytest.mark.asyncio
async def test_livez_ok():
    transport = ASGITransport(app=app)
    async with HTTPXAsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/livez")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


@pytest.mark.asyncio
async def test_readyz_success(monkeypatch):
    async def fake_db():
        return {"connected": True, "vector_extension": True}

    async def fake_llm():
        return {"status": "ok", "latency_ms": 1.2}

    monkeypatch.setattr(health_module, "_check_database", fake_db)
    monkeypatch.setattr(health_module, "_check_llm", fake_llm)

    transport = ASGITransport(app=app)
    async with HTTPXAsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/readyz")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["database"]["connected"] is True
    assert payload["llm"]["status"] == "ok"


@pytest.mark.asyncio
async def test_readyz_failure(monkeypatch):
    async def fake_db():
        return {"connected": True, "vector_extension": False}

    async def fake_llm():
        return {"status": "error", "detail": "boom"}

    monkeypatch.setattr(health_module, "_check_database", fake_db)
    monkeypatch.setattr(health_module, "_check_llm", fake_llm)

    transport = ASGITransport(app=app)
    async with HTTPXAsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/readyz")
    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"]["vector_extension"] is False
    assert payload["llm"]["status"] == "error"


def test_health_deprecated():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers.get("Deprecation") == "true"
    assert "successor-version" in response.headers.get("Link", "")
    assert response.json()["status"] == "ok"

