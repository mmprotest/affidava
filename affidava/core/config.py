"""Backwards compatible shim for legacy configuration imports."""

from __future__ import annotations

from affidava.config import AppSettings as Settings  # noqa: F401
from affidava.config import get_settings, settings  # noqa: F401

__all__ = ["Settings", "get_settings", "settings"]

