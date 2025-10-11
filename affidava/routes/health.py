"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from ..core.auth import get_auth_dependency

router = APIRouter(prefix="/health", tags=["health"], dependencies=[get_auth_dependency()])


@router.get("", summary="Health check")
async def health() -> dict[str, str]:
    """Return API status."""
    return {"status": "ok"}
