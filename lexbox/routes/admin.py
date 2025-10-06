"""Administrative endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from ..core.auth import get_auth_dependency
from ..core.config import settings

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[get_auth_dependency()])


@router.get("/config")
async def get_config() -> dict[str, str | int | float]:
    """Return a subset of runtime configuration."""
    return {
        "model_provider": settings.model_provider,
        "model_name": settings.model_name,
        "embed_model": settings.embed_model,
        "top_k": settings.top_k,
    }
