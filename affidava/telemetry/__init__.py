"""Telemetry instrumentation helpers."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI

try:  # pragma: no cover - optional dependency
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    _OTEL_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover - optional dependency missing
    trace = None  # type: ignore[assignment]
    OTLPSpanExporter = None  # type: ignore[assignment]
    FastAPIInstrumentor = None  # type: ignore[assignment]
    HTTPXClientInstrumentor = None  # type: ignore[assignment]
    Psycopg2Instrumentor = None  # type: ignore[assignment]
    Resource = None  # type: ignore[assignment]
    TracerProvider = None  # type: ignore[assignment]
    BatchSpanProcessor = None  # type: ignore[assignment]
    _OTEL_AVAILABLE = False

try:  # pragma: no cover - optional dependency
    from prometheus_fastapi_instrumentator import Instrumentator

    _PROM_AVAILABLE = True
except ModuleNotFoundError:  # pragma: no cover - optional dependency missing
    Instrumentator = None  # type: ignore[assignment]
    _PROM_AVAILABLE = False

from affidava.config import settings

_logger = logging.getLogger("affidava.telemetry")
_tracing_configured = False
_metrics_instrumentator: Instrumentator | None = None


def _configure_tracing(app: FastAPI) -> None:
    global _tracing_configured
    if _tracing_configured:
        return
    telemetry = settings.telemetry()
    if not telemetry.enable_tracing:
        _logger.info("OpenTelemetry tracing disabled")
        return
    if not _OTEL_AVAILABLE:
        _logger.warning("OpenTelemetry packages not installed; tracing disabled")
        return
    resource = Resource.create({"service.name": telemetry.service_name})
    provider = TracerProvider(resource=resource)
    exporter_kwargs: dict[str, Any] = {}
    if telemetry.otlp_endpoint:
        exporter_kwargs["endpoint"] = telemetry.otlp_endpoint
    if telemetry.otlp_headers:
        exporter_kwargs["headers"] = telemetry.otlp_headers
    exporter = OTLPSpanExporter(**exporter_kwargs)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)
    HTTPXClientInstrumentor().instrument()
    Psycopg2Instrumentor().instrument()
    _tracing_configured = True
    _logger.info("OpenTelemetry tracing configured", extra={"endpoint": telemetry.otlp_endpoint})


def _configure_metrics(app: FastAPI) -> None:
    global _metrics_instrumentator
    telemetry = settings.telemetry()
    if not telemetry.enable_metrics:
        _logger.info("Prometheus metrics disabled")
        return
    if not _PROM_AVAILABLE:
        _logger.warning("prometheus-fastapi-instrumentator not installed; metrics disabled")
        return
    if _metrics_instrumentator is None and Instrumentator is not None:
        _metrics_instrumentator = Instrumentator()
        _metrics_instrumentator.instrument(app).expose(app, include_in_schema=False)
        _logger.info("Prometheus metrics instrumented")


def configure_telemetry(app: FastAPI) -> None:
    """Configure tracing and metrics based on settings."""

    _configure_tracing(app)
    _configure_metrics(app)
