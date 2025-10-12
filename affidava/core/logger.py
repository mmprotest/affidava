"""Application logging helpers."""

from __future__ import annotations

import logging
import re
import sys
import uuid
from contextvars import ContextVar
from datetime import datetime
from typing import Any

from pythonjsonlogger import jsonlogger

from .config import settings

correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")


class CorrelationIdFilter(logging.Filter):
    """Inject the correlation id into log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = correlation_id_var.get() or str(uuid.uuid4())
        return True


class UTCFormatter(jsonlogger.JsonFormatter):
    """Ensure timestamps are in UTC ISO format."""

    def add_fields(self, log_record: dict[str, Any], record: logging.LogRecord, message_dict: dict[str, Any]) -> None:
        super().add_fields(log_record, record, message_dict)
        log_record.setdefault("timestamp", datetime.utcnow().isoformat() + "Z")
        log_record.setdefault("level", record.levelname)
        log_record.setdefault("logger", record.name)


REDACTION_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE), "[redacted-email]"),
    (re.compile(r"\b\d{2,}[\- ]?\d{2,}[\- ]?\d{2,}\b"), "[redacted-number]"),
)


class RedactionFilter(logging.Filter):
    """Scrub common PII patterns from log records."""

    @staticmethod
    def _redact_value(value: str) -> str:
        result = value
        for pattern, replacement in REDACTION_PATTERNS:
            result = pattern.sub(replacement, result)
        return result

    def filter(self, record: logging.LogRecord) -> bool:  # noqa: D401 - standard logging API
        if isinstance(record.msg, str):
            record.msg = self._redact_value(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(self._redact_value(arg) if isinstance(arg, str) else arg for arg in record.args)
        for key, value in list(record.__dict__.items()):
            if isinstance(value, str):
                record.__dict__[key] = self._redact_value(value)
        return True


def configure_logging() -> None:
    """Configure application logging."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(UTCFormatter())
    handler.addFilter(CorrelationIdFilter())
    handler.addFilter(RedactionFilter())

    logging.basicConfig(level=settings.log_level, handlers=[handler], force=True)


def set_correlation_id(value: str) -> None:
    """Set the correlation id for the current context."""
    correlation_id_var.set(value)


def clear_correlation_id() -> None:
    """Clear the correlation id."""
    correlation_id_var.set("")


def get_audit_logger() -> logging.Logger:
    """Return logger for audit events."""
    return logging.getLogger("affidava.audit")


def get_app_logger() -> logging.Logger:
    """Return main application logger."""
    return logging.getLogger("affidava")


configure_logging()
audit_logger = get_audit_logger()
app_logger = get_app_logger()
