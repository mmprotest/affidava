# Observability

Affidava exposes liveness, readiness, tracing, and metrics hooks suitable for production platforms.

## Endpoints

| Endpoint | Purpose |
|----------|---------|
| `/livez` | Lightweight liveness probe. Returns `200` when the process loop is healthy. |
| `/readyz` | Readiness probe that checks Postgres connectivity, pgvector availability, and the configured LLM backend. Returns `503` when dependencies are unavailable. |
| `/metrics` | Prometheus metrics exposed via [`prometheus-fastapi-instrumentator`](https://github.com/trallnag/prometheus-fastapi-instrumentator). |
| `/health` | **Deprecated**. Remains for compatibility but emits a `Deprecation` header referencing this document. |

All responses include `X-Request-Id` if supplied (or generated) to ease correlation across logs and traces.

## OpenTelemetry

Tracing is disabled by default. Enable via environment variables:

```bash
TELEMETRY_ENABLE_TRACING=true
TELEMETRY_OTLP_ENDPOINT=otel-collector:4317
TELEMETRY_OTLP_HEADERS={"authorization":"Bearer <token>"}
TELEMETRY_SERVICE_NAME=affidava-prod
```

The application auto-instruments FastAPI, HTTPX, and psycopg clients. Configure your collector (e.g. OTEL Collector, Jaeger, Tempo) to ingest OTLP gRPC traffic.

## Prometheus

Metrics are available when `TELEMETRY_ENABLE_METRICS=true` (default). Scrape `/metrics` using Prometheus or enable the Helm `serviceMonitor` toggle:

```yaml
serviceMonitor:
  enabled: true
  namespace: observability
  interval: 30s
```

## Request Correlation

The middleware adds `X-Request-Id` to every response, logs start/completion events, and propagates the ID into OpenTelemetry trace contexts. When forwarding requests, set `X-Request-Id` to maintain continuity.

## Health Checks in Kubernetes

The Helm chart configures:

```yaml
livenessProbe:
  httpGet:
    path: /livez
    port: http
readinessProbe:
  httpGet:
    path: /readyz
    port: http
```

These probes ensure pods only accept traffic once the database and LLM integrations are reachable.
