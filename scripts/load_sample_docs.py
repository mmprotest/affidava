"""Load sample documents into the Affidava index."""

from __future__ import annotations

import argparse
import asyncio
import time
from pathlib import Path
from typing import Sequence

from affidava.rag.indexer import IndexService, chunk_text
from affidava.rag.loader import load_documents_from_directory


async def load_docs(doc_path: Path) -> None:
    """Load documents from the path into the RAG index."""
    index_service = IndexService()
    documents = await load_documents_from_directory(doc_path)
    documents = [doc for doc in documents if doc.path.suffix.lower() == ".txt"]
    start = time.perf_counter()
    await index_service.index_documents(documents)
    await index_service.close()
    elapsed = time.perf_counter() - start
    chunk_count = sum(len(chunk_text(doc.text)) for doc in documents)
    print(
        f"Indexed {len(documents)} files into {chunk_count} chunks in {elapsed:.2f}s",
        flush=True,
    )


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
