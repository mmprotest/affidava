"""FastAPI application for Affidava."""

from __future__ import annotations

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .auth import UserContext, require_user
from .auth.deps import API_KEY_HEADER
from .config import settings
from .core.ratelimit import rate_limiter
from .middleware import REQUEST_ID_HEADER, configure_middleware
from .routes import admin, chat, health, index, office
from .telemetry import configure_telemetry

app = FastAPI(title="Affidava API", version="0.2.0")
configure_middleware(app)


@app.middleware("http")
async def enforce_rate_limit(request: Request, call_next):  # type: ignore[type-arg]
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
    allow_headers=["*", API_KEY_HEADER, "Authorization", REQUEST_ID_HEADER],
)


app.include_router(health.router)
app.include_router(chat.router)
app.include_router(index.router)
if settings.admin_routes_enabled():
    app.include_router(admin.router)
app.include_router(office.router)

app.mount("/static", StaticFiles(directory="affidava/static"), name="static")
configure_telemetry(app)


@app.get("/")
async def root(_: UserContext = Depends(require_user())) -> JSONResponse:  # noqa: B008
    """Root endpoint."""
    return JSONResponse({"message": "Affidava API running", "auth_mode": settings.auth_mode})
