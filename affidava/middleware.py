"""Application middleware components."""

from __future__ import annotations

import uuid

import anyio
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import ASGIApp

from affidava.config import settings
from affidava.core.logger import app_logger, clear_correlation_id, set_correlation_id

REQUEST_ID_HEADER = "X-Request-Id"


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Inject request IDs and enforce per-request timeouts."""

    def __init__(self, app: ASGIApp, timeout_seconds: int | None = None) -> None:
        super().__init__(app)
        self.timeout_seconds = timeout_seconds or settings.request_timeout_seconds

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:  # type: ignore[override]
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        request.state.request_id = request_id
        set_correlation_id(request_id)
        app_logger.info(
            "request_started",
            extra={"path": request.url.path, "method": request.method, "request_id": request_id},
        )
        response: Response
        try:
            with anyio.fail_after(self.timeout_seconds):
                response = await call_next(request)
        except TimeoutError:
            app_logger.warning(
                "request_timeout",
                extra={"path": request.url.path, "method": request.method, "request_id": request_id},
            )
            response = JSONResponse({"detail": "Request timed out"}, status_code=504)
        else:
            app_logger.info(
                "request_completed",
                extra={
                    "path": request.url.path,
                    "method": request.method,
                    "request_id": request_id,
                    "status_code": response.status_code,
                },
            )
        finally:
            clear_correlation_id()
        response.headers.setdefault(REQUEST_ID_HEADER, request_id)
        return response


def configure_middleware(app: FastAPI) -> None:
    """Register core middleware for the FastAPI application."""

    app.add_middleware(RequestContextMiddleware, timeout_seconds=settings.request_timeout_seconds)

