"""Audit event logging utilities."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from .config import settings

VOWELS = set("aeiouAEIOU")


def _audit_dir() -> Path:
    directory = Path(settings.audit_log_dir)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _event_path() -> Path:
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    return _audit_dir() / f"events-{today}.jsonl"


def _latest_event_file() -> Path | None:
    directory = _audit_dir()
    files = sorted(directory.glob("events-*.jsonl"))
    if not files:
        return None
    return files[-1]


def _hash_api_key(value: str | None) -> str:
    if not value:
        return "anonymous"
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return digest[:8]


def _redact_preview(text: str) -> str:
    preview = text[:80]
    return "".join("*" if char in VOWELS else char for char in preview)


def record_event(
    *,
    api_key: str | None,
    endpoint: str,
    latency_ms: float,
    provider: str | None,
    model: str | None,
    tokens_in: int | None,
    tokens_out: int | None,
    top_k: int,
    sources: Sequence[str],
    query: str,
    response_guard: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """Append a structured audit event to the daily JSONL file."""
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_key_hash": _hash_api_key(api_key),
        "endpoint": endpoint,
        "latency_ms": round(latency_ms, 2),
        "provider": provider,
        "model": model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "top_k": top_k,
        "sources": list(sources),
        "query_length": len(query),
        "query_preview": _redact_preview(query),
    }
    if response_guard:
        event["guard"] = response_guard
    if extra:
        event.update(extra)
    path = _event_path()
    with path.open("a", encoding="utf-8") as handle:
        json.dump(event, handle)
        handle.write("\n")


def read_recent_events(limit: int) -> list[dict[str, Any]]:
    """Read the most recent events from the latest JSONL file."""
    path = _latest_event_file()
    if path is None or not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        lines = handle.readlines()[-limit:]
    events = []
    for line in lines:
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events
