"""FastAPI application for Lexbox."""

from __future__ import annotations

import uuid
from typing import Callable

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .core.auth import API_KEY_HEADER, api_key_auth
from .core.logger import app_logger, clear_correlation_id, set_correlation_id
from .routes import admin, chat, health, index, office

app = FastAPI(title="Lexbox API", version="0.1.0")


@app.middleware("http")
async def add_correlation_id(request: Request, call_next: Callable):  # type: ignore[type-arg]
    """Add correlation ID and structured logging."""
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    set_correlation_id(correlation_id)
    app_logger.info(
        "request_started",
        extra={"path": request.url.path, "method": request.method, "correlation_id": correlation_id},
    )
    try:
        response = await call_next(request)
    finally:
        clear_correlation_id()
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*", API_KEY_HEADER],
)

app.include_router(health.router)
app.include_router(chat.router)
app.include_router(index.router)
app.include_router(admin.router)
app.include_router(office.router)

app.mount("/static", StaticFiles(directory="lexbox/static"), name="static")


@app.get("/")
async def root(_: str = Depends(api_key_auth)) -> JSONResponse:
    """Root endpoint."""
    return JSONResponse({"message": "Lexbox API running"})
