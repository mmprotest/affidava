"""Simple API key authentication dependency."""

from __future__ import annotations

import secrets
import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from .config import settings
from .logger import audit_logger

API_KEY_HEADER = "X-API-KEY"


async def api_key_auth(x_api_key: Annotated[str | None, Header(alias=API_KEY_HEADER)]) -> str:
    """Validate the API key header."""
    if x_api_key is None or not secrets.compare_digest(x_api_key, settings.api_key):
        audit_logger.warning(
            "unauthorised_request",
            extra={"event": "auth_failure", "correlation_id": str(uuid.uuid4())},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")
    return x_api_key


def get_auth_dependency() -> Depends:
    """Return the dependency callable for router inclusion."""
    return Depends(api_key_auth)
