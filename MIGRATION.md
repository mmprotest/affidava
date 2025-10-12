# Affidava Deployment Migration Notes

This document highlights the operational changes introduced in the 0.2 series so
operators can upgrade safely.

## Authentication
- OIDC is now the primary authentication mechanism. Configure the new environment
  variables `OIDC_ISSUER`, `OIDC_AUDIENCE`, `OIDC_JWKS_URL`, `OIDC_ALLOWED_GROUPS`,
  and `OIDC_ROLE_MAP` before rollout.
- Legacy API key authentication remains available for service integrations but is
  formally deprecated. Calls authenticated via API key return a `Deprecation`
  response header.

## Health Probes
- `/livez` and `/readyz` replace the legacy `/health` endpoint. Update load
  balancer and Kubernetes probes accordingly.
- `/health` continues to return `200 OK` and includes a `Deprecation` header to
  aid transition.

## Telemetry & Observability
- OpenTelemetry tracing can be enabled with `TELEMETRY_ENABLE_TRACING=true` and
  the relevant OTLP configuration variables. The system degrades gracefully if
  the OpenTelemetry client libraries are not installed.
- Prometheus scraping is available via `/metrics` when
  `TELEMETRY_ENABLE_METRICS=true`.

## Middleware
- Requests now carry an `X-Request-Id` header. Upstream systems should preserve
  this header so that logs and traces can be correlated across services.
- A default 30 second timeout is enforced per request. The value is tunable via
  `REQUEST_TIMEOUT_SECONDS`.

## Helm Chart
- Production deployments can adopt the new Helm chart under `charts/affidava/`.
  Review `docs/deploy-helm.md` for values examples and required secrets.

## Regression Testing
- Run `make lint type test` prior to rollout to ensure the environment meets the
  new linting and typing expectations.
- Use `make eval` to execute the new RAG evaluation harness; production rollouts
  are blocked in CI if faithfulness or retrieval metrics fall below threshold.

For additional details consult `CHANGELOG.md` and the documentation referenced
in the README.
