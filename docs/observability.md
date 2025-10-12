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

### Sampling & Retention

- Default sampling rate is `0`. Override with `OTEL_TRACES_SAMPLER=parentbased_traceidratio` and `OTEL_TRACES_SAMPLER_ARG=0.25` (25%) for production clusters.
- Export traces to storage that meets your firm's retention and residency rules. Apply DLP scanners (email/matter ID regex) before shipping to third-party SaaS collectors.
- Keep audit traces (security-relevant spans) for at least 7 years or per jurisdictional policy; general performance traces can rotate every 30 days.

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

## Log Redaction & Audit Streams

- The logging pipeline applies a regex redaction filter before emitting JSON. Email addresses, matter references, and other obvious identifiers are substituted with `[redacted-*]` markers.
- Audit events are written to daily JSONL files under `AUDIT_LOG_DIR` (default `./.audits`). Each event includes hashed API keys, query length, and an obfuscated preview. Configure a filebeat/Fluent Bit shipper to send the stream to an append-only store (e.g. S3 with Object Lock).
- Set `AUDIT_RETENTION_DAYS` in your log management tier to align with client data-destruction windows. Pair exports with DLP scanning before forwarding to SaaS SIEM tooling.
