"""Simple metrics helpers."""

from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Iterator


@contextmanager
def timing() -> Iterator[float]:
    """Yield elapsed time in seconds."""
    start = time.perf_counter()
    yield start
    end = time.perf_counter()
    elapsed = end - start
    print({"metric": "duration_seconds", "value": elapsed})
