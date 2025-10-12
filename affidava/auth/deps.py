"""Authentication dependencies for FastAPI endpoints."""

from __future__ import annotations

from typing import Awaitable, Callable

from fastapi import HTTPException, Request, Response, status

from affidava.config import settings

from .apikey import API_KEY_HEADER, authenticate_api_key
from .models import UserContext
from .oidc import OIDCIdentity, get_validator

VALID_ROLES = {"admin", "user", "read_only"}


def _extract_bearer_token(request: Request) -> str | None:
    header = request.headers.get("Authorization")
    if not header:
        return None
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        return None
    return token.strip()


def _user_from_oidc(identity: OIDCIdentity, token: str) -> UserContext:
    return UserContext(
        subject=identity.subject,
        email=identity.email,
        name=identity.name,
        roles=identity.roles,
        token=token,
        auth_mode="oidc",
    )


def _ensure_role(context: UserContext, required_role: str | None) -> None:
    if required_role is None:
        return
    if required_role not in VALID_ROLES:
        raise RuntimeError(f"Unsupported role requirement: {required_role}")
    if not context.has_role(required_role):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")


def require_user(required_role: str | None = None) -> Callable[[Request, Response], Awaitable[UserContext]]:
    """Return a dependency enforcing authentication and optional RBAC."""

    async def dependency(request: Request, response: Response) -> UserContext:
        mode = settings.auth_mode.lower()
        if mode == "oidc":
            token = _extract_bearer_token(request)
            if token is None:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
            validator = await get_validator()
            identity = await validator.validate(token)
            context = _user_from_oidc(identity, token)
        elif mode == "apikey":
            context = authenticate_api_key(request, response)
        else:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Unsupported auth mode")
        _ensure_role(context, required_role)
        response.headers.setdefault("X-Authenticated-User", context.subject)
        return context

    return dependency


__all__ = ["API_KEY_HEADER", "require_user", "UserContext"]

