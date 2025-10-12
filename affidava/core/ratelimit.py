"""In-memory token bucket rate limiter."""

from __future__ import annotations

from dataclasses import dataclass
from threading import Lock
from time import monotonic
from typing import Tuple

from .config import settings


@dataclass
class _Bucket:
    tokens: float
    last_refill: float


class RateLimiter:
    """A simple sliding-window token bucket per key."""

    def __init__(self, rate: float, burst: int) -> None:
        self.rate = max(rate, 0.0)
        self.burst = max(burst, 0)
        self._lock = Lock()
        self._buckets: dict[str, _Bucket] = {}

    def check(self, key: str) -> Tuple[bool, int]:
        """Consume a token for the provided key."""
        if self.rate <= 0 or self.burst <= 0:
            return True, 0
        now = monotonic()
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = _Bucket(tokens=float(self.burst), last_refill=now)
            else:
                elapsed = max(0.0, now - bucket.last_refill)
                bucket.tokens = min(float(self.burst), bucket.tokens + elapsed * self.rate)
                bucket.last_refill = now
            if bucket.tokens < 1.0:
                retry_seconds = (1.0 - bucket.tokens) / self.rate if self.rate else 1.0
                self._buckets[key] = bucket
                return False, int(retry_seconds * 1000)
            bucket.tokens -= 1.0
            self._buckets[key] = bucket
            return True, 0

    def reset(self) -> None:
        """Clear all tracked buckets."""
        with self._lock:
            self._buckets.clear()

    def configure(self, *, rate: float | None = None, burst: int | None = None) -> None:
        """Update limiter parameters and reset state."""
        with self._lock:
            if rate is not None:
                self.rate = max(rate, 0.0)
            if burst is not None:
                self.burst = max(burst, 0)
            self._buckets.clear()


rate_limiter = RateLimiter(settings.rate_limit_rps, settings.rate_limit_burst)
