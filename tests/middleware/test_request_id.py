from __future__ import annotations

import anyio
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from affidava.config import settings
from affidava.middleware import REQUEST_ID_HEADER, configure_middleware


def create_test_app() -> FastAPI:
    app = FastAPI()

    @app.get("/ping")
    async def ping():
        return {"status": "ok"}

    @app.get("/slow")
    async def slow():
        await anyio.sleep(0.2)
        return JSONResponse({"status": "slow"})

    configure_middleware(app)
    return app


def test_request_id_generated():
    app = create_test_app()
    client = TestClient(app)
    response = client.get("/ping")
    assert response.status_code == 200
    assert REQUEST_ID_HEADER in response.headers
    assert response.headers[REQUEST_ID_HEADER]


def test_request_id_propagated():
    app = create_test_app()
    client = TestClient(app)
    response = client.get("/ping", headers={REQUEST_ID_HEADER: "abc-123"})
    assert response.status_code == 200
    assert response.headers[REQUEST_ID_HEADER] == "abc-123"


def test_request_timeout(monkeypatch):
    app = FastAPI()

    @app.get("/slow")
    async def slow():
        await anyio.sleep(0.2)
        return {"status": "ok"}

    monkeypatch.setattr(settings, "request_timeout_seconds", 0.05)
    configure_middleware(app)
    client = TestClient(app)
    response = client.get("/slow")
    assert response.status_code == 504
    assert response.json()["detail"] == "Request timed out"
