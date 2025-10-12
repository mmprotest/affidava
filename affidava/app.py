"""FastAPI application for Affidava."""

from __future__ import annotations

import uuid
from typing import Callable

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .core.auth import API_KEY_HEADER, api_key_auth
from .core.logger import app_logger, clear_correlation_id, set_correlation_id
from .core.ratelimit import rate_limiter
from .routes import admin, chat, health, index, office

app = FastAPI(title="Affidava API", version="0.1.0")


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


@app.middleware("http")
async def enforce_rate_limit(request: Request, call_next: Callable):  # type: ignore[type-arg]
    api_key = request.headers.get(API_KEY_HEADER)
    if api_key:
        allowed, retry_after_ms = rate_limiter.check(api_key)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"error": "Rate limit exceeded", "retry_after_ms": retry_after_ms},
                headers={"Retry-After": str(max(1, retry_after_ms // 1000))},
            )
    return await call_next(request)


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

app.mount("/static", StaticFiles(directory="affidava/static"), name="static")


@app.get("/")
async def root(_: str = Depends(api_key_auth)) -> JSONResponse:
    """Root endpoint."""
    return JSONResponse({"message": "Affidava API running"})
