"""Uvicorn entrypoint with TLS."""

from __future__ import annotations

import uvicorn

from .core.config import settings


def main() -> None:
    """Run uvicorn with TLS certificates."""
    uvicorn.run(
        "affidava.app:app",
        host="0.0.0.0",
        port=8000,
        ssl_certfile=settings.ssl_cert_path,
        ssl_keyfile=settings.ssl_key_path,
    )


if __name__ == "__main__":
    main()
