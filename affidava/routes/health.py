"""Health, readiness, and liveness endpoints."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text

from ..db.session import get_engine
from ..llm.client import get_llm_provider

router = APIRouter(tags=["health"])

_LLM_CACHE_TTL = 60.0
_llm_status: dict[str, Any] = {"status": "unknown"}
_llm_cache_expiry = 0.0


async def _check_database() -> dict[str, Any]:
    outcome: dict[str, Any] = {"connected": False, "vector_extension": False}
    engine = get_engine()
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            outcome["connected"] = True
            result = await conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')")
            )
            outcome["vector_extension"] = bool(result.scalar())
    except Exception as exc:  # pragma: no cover - defensive logging
        outcome["error"] = str(exc)
    return outcome


async def _check_llm() -> dict[str, Any]:
    global _llm_status, _llm_cache_expiry
    now = time.monotonic()
    if now < _llm_cache_expiry:
        return _llm_status
    provider = get_llm_provider()
    try:
        start = time.perf_counter()
        await asyncio.wait_for(
            provider.chat(
                [
                    {"role": "system", "content": "Health probe"},
                    {"role": "user", "content": "Reply with OK"},
                ],
                temperature=0.0,
                max_tokens=1,
            ),
            timeout=5,
        )
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        _llm_status = {"status": "ok", "latency_ms": latency_ms}
    except Exception as exc:  # pragma: no cover - network failures
        _llm_status = {"status": "error", "detail": str(exc)}
    _llm_cache_expiry = now + _LLM_CACHE_TTL
    return _llm_status


@router.get("/livez", summary="Liveness probe")
async def livez() -> dict[str, str]:
    """Return liveness state."""

    return {"status": "alive"}


@router.get("/readyz", summary="Readiness probe")
async def readyz() -> JSONResponse:
    """Check dependencies for readiness."""

    database = await _check_database()
    llm = await _check_llm()
    ready = bool(database.get("connected")) and bool(database.get("vector_extension")) and llm.get("status") == "ok"
    payload = {"status": "ready" if ready else "degraded", "database": database, "llm": llm}
    status_code = 200 if ready else 503
    return JSONResponse(status_code=status_code, content=payload)


@router.get("/health", summary="Legacy health endpoint", deprecated=True)
async def health(response: Response) -> dict[str, str]:
    """Legacy health endpoint retained for backward compatibility."""

    response.headers["Deprecation"] = "true"
    response.headers["Link"] = (
        "<https://github.com/affidava/affidava/blob/main/docs/observability.md>; rel=\"successor-version\""
    )
    return {"status": "ok", "message": "Use /livez and /readyz"}

