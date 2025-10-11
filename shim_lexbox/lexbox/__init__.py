"""Compatibility shim for the legacy `lexbox` package name."""
from __future__ import annotations

import sys
import warnings

warnings.warn(
    "Lexbox has been renamed to Affidava. Please 'pip install affidava' and update imports.",
    DeprecationWarning,
    stacklevel=2,
)
print(
    "Lexbox has been renamed to Affidava. Please install 'affidava' and update imports.",
    file=sys.stderr,
)

try:
    from affidava import *  # noqa: F401,F403
    try:
        from affidava import __all__ as _affidava_all  # type: ignore[attr-defined]
    except (ImportError, AttributeError):
        _affidava_all = [name for name in globals() if not name.startswith("_")]
    __all__ = list(_affidava_all)
except Exception as exc:  # pragma: no cover - surface any import issues immediately
    raise RuntimeError("Failed to import Affidava from the lexbox shim") from exc
