"""Legacy API key authentication support."""

from __future__ import annotations

import hashlib
import secrets

from fastapi import HTTPException, Request, Response, status

from affidava.config import settings

from .models import UserContext

API_KEY_HEADER = "X-API-KEY"


def _hash_identifier(value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return digest[:12]


def authenticate_api_key(request: Request, response: Response) -> UserContext:
    """Validate the legacy API key header and build a user context."""

    provided = request.headers.get(API_KEY_HEADER)
    if provided is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing API key")
    if not secrets.compare_digest(provided, settings.api_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    if settings.auth_mode.lower() == "apikey":
        response.headers.setdefault("Deprecation", "true")
        response.headers.setdefault(
            "Link",
            "<https://github.com/affidava/affidava/blob/main/docs/auth.md>; rel=\"deprecation\"",
        )

    subject = f"apikey:{_hash_identifier(provided)}"
    roles = frozenset({"admin", "user", "read_only"})
    return UserContext(
        subject=subject,
        email=None,
        name="API Key",
        roles=roles,
        token=None,
        auth_mode="apikey",
    )

