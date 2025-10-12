# Architecture Overview

Affidava is composed of modular services that can be deployed entirely within a firm's private infrastructure. The diagram below outlines the primary components and trust boundaries.

```
+-------------------+        +-------------------+        +------------------+
| Word/Outlook      | HTTPS  | Affidava API      | gRPC   | LLM Provider     |
| Office Add-ins    +------->+ (FastAPI + RAG)   +------->+ (Ollama/OpenAI)  |
| (browser iframe)  |        |                   |        |                  |
+-------------------+        |  ^          ^     |        +------------------+
                             |  |          |     |
                             |  |          |     |
                             |  |          |     |
                             v  |          |     v
                        +----------+   +---------+
                        | Postgres |   | OTLP    |
                        | +pgvector|   | Collector|
                        +----------+   +---------+
```

## Components

### Office Add-ins
- Task panes for Word and Outlook served from `/office/taskpane`.
- Authenticate via Office.js SSO against the firm's IdP (OIDC access tokens stored in memory only).
- Communicate with the API over HTTPS using the bearer token; fall back to informative error states when the token expires.

### API Layer
- FastAPI application exposing `/chat`, `/index`, `/office`, `/readyz`, `/metrics`, and optional `/admin/*` routes.
- Middleware enforces request IDs, per-user rate limiting, structured logging with redaction, and configurable request timeouts.
- RBAC is derived from OIDC group claims mapped to `admin`, `user`, and `read_only` roles.

### Retrieval-Augmented Generation (RAG)
- `RetrieverService` queries `document_chunks` in Postgres/pgvector using semantic fallback search.
- `GeneratorService` assembles prompt context and calls the configured LLM provider. Guardrails emit a refusal message when no supporting evidence is retrieved.
- Prompt definitions (`config/prompts/*.yaml`) are versioned and hot-swappable via `/admin/switch-prompt` when admin routes are enabled.

### Data Tier
- Postgres with the `pgvector` extension stores chunked documents and metadata (doc ID, pinpoint, quote span).
- `IndexService` ingests text files using deterministic fake embeddings—replace with your embedding model if desired.
- Backups leverage WAL archiving and daily dumps; vector data can be rebuilt from the document corpus.

### LLM Providers
- Pluggable drivers for Ollama (self-hosted) and OpenAI-compatible endpoints.
- Runtime configuration stored under `.runtime/model.json`; administrators can switch providers without redeploying.
- Smoke tests patch in a deterministic stub to validate citation rendering without hitting external APIs.

### Telemetry & Audit
- OpenTelemetry exporters send traces/metrics to an OTLP collector; sampling defaults to 0% until explicitly enabled.
- Audit logs append JSONL files with hashed principals and redacted previews. Ship to WORM storage for compliance.

## Security Boundaries

- **Edge** – TLS terminates at the ingress controller with HSTS, mTLS optional for internal clients.
- **Management** – `/admin/*` routes are disabled in production unless `ENABLE_ADMIN_ROUTES=true`. Consider hosting them on an internal-only ingress.
- **Data** – Postgres credentials and API secrets are sourced from Kubernetes secrets managers. Rotate every 90 days or on incident.
- **Third-Party LLMs** – When using SaaS LLMs, establish DPAs and pin data residency (e.g. Azure OpenAI in-region). Configure the proxy to strip client-identifying information where possible.

## Deployment Footprint

- Docker images are built on `python:3.11-slim` with non-root user `appuser`, pinned digests, and Cosign signatures.
- Helm chart ships with non-root pod security context, NetworkPolicy, liveness/readiness probes, and optional HPA/backup integration.
- Docker Compose bundles Postgres, Ollama, and the API for local evaluation; production deployments should use managed database services and dedicated observability stacks.

Refer to the [operations playbook](operations-playbook.md) for day-2 tasks such as credential rotation, backup validation, and failover drills.
