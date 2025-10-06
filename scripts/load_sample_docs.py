"""Load sample documents into the Lexbox index."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from typing import Sequence

from lexbox.rag.loader import load_documents_from_directory
from lexbox.rag.indexer import IndexService

async def load_docs(doc_path: Path) -> None:
    """Load documents from the path into the RAG index."""
    index_service = IndexService()
    documents = await load_documents_from_directory(doc_path)
    await index_service.index_documents(documents)
    await index_service.close()


def main(argv: Sequence[str] | None = None) -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path",
        type=Path,
        help="Directory containing documents to ingest",
    )
    args = parser.parse_args(argv)
    asyncio.run(load_docs(args.path))


if __name__ == "__main__":
    main()
