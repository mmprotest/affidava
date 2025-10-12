"""Shared authentication models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class UserContext:
    """Represents the authenticated principal for the current request."""

    subject: str
    email: str | None
    name: str | None
    roles: frozenset[str]
    token: str | None
    auth_mode: str

    def has_role(self, role: str) -> bool:
        """Return True if the user holds the requested role."""
        return role in self.roles

