"""Initialise the Postgres database with pgvector and Affidava tables."""

from __future__ import annotations

import argparse
import asyncio
from typing import Sequence

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from affidava.db.base import Base
from affidava.db.session import get_engine


async def enable_pgvector(engine: AsyncEngine) -> None:
    """Ensure the pgvector extension is enabled."""
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))


async def create_tables(engine: AsyncEngine) -> None:
    """Create database tables."""
    async with engine.begin() as conn:  # type: ignore[call-arg]
        await conn.run_sync(Base.metadata.create_all)


async def run(database_url: str) -> None:
    """Run initialisation tasks."""
    engine = get_engine(database_url)
    await enable_pgvector(engine)
    await create_tables(engine)
    await engine.dispose()


async def main_async(database_url: str) -> None:
    """Entrypoint for async initialisation."""
    await run(database_url)
    print("Database initialised with pgvector and tables.")


def main(argv: Sequence[str] | None = None) -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url",
        default="postgresql+psycopg://postgres:postgres@localhost:5432/affidava",
        help="Database URL to connect to",
    )
    args = parser.parse_args(argv)
    asyncio.run(main_async(args.database_url))


if __name__ == "__main__":
    main()
