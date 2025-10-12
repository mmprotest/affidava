# Deploying with Helm

This chart targets production-grade Kubernetes clusters with hardened defaults.

## Prerequisites

* Kubernetes 1.24+
* Helm 3.10+
* Postgres with the `pgvector` extension and database credentials stored in a Secret
* Accessible LLM backend (Ollama/OpenAI-compatible)
* Cluster-level secret manager (e.g. External Secrets Operator, AWS Secrets Manager) for OIDC keys and API tokens

## Quickstart

```bash
helm repo add affidava https://example.com/helm-charts
helm upgrade --install affidava charts/affidava \
  --set image.repository=ghcr.io/affidava/affidava \
  --set image.tag=0.2.0 \
  --set secrets.environment.DATABASE_URL=postgresql+psycopg://user:pass@db:5432/affidava \
  --set secrets.environment.OPENAI_API_KEY=placeholder \
  --set secrets.environment.OIDC_ISSUER=https://login.microsoftonline.com/<tenant>/v2.0 \
  --set secrets.environment.OIDC_AUDIENCE=api://affidava \
  --set secrets.environment.OIDC_JWKS_URL=https://login.microsoftonline.com/<tenant>/discovery/v2.0/keys
```

The chart enforces:

* Non-root containers (`runAsUser=1000`) with `readOnlyRootFilesystem`
* Dropped Linux capabilities
* Optional PodSecurityPolicy (`hardenedPodSecurityPolicy.enabled=true`)
* Liveness/readiness probes using `/livez` and `/readyz`
* NetworkPolicy restricting ingress to the defined CIDRs
* `tmp` mounted as `emptyDir` with optional size limits to reduce data at rest

## Values Overview

Key parameters from `values.yaml`:

| Key | Description |
|-----|-------------|
| `replicaCount` | Number of API replicas |
| `image.repository` / `tag` / `digest` | Container image settings |
| `config.environment` | Non-secret environment variables |
| `secrets.environment` | Sensitive configuration (loaded as a Secret) |
| `serviceMonitor.enabled` | Creates a ServiceMonitor for Prometheus Operator |
| `hpa.enabled` | Enable HorizontalPodAutoscaler |
| `networkPolicy.allowedCIDRs` | Restrict inbound access |

## Example Production Override

`values-prod.yaml`:

```yaml
replicaCount: 3
image:
  repository: ghcr.io/affidava/affidava
  tag: 0.2.0
serviceAccount:
  annotations:
    eks.amazonaws.com/role-arn: arn:aws:iam::123456789012:role/affidava-service
config:
  environment:
    AUTH_MODE: oidc
    LOG_LEVEL: INFO
    REQUEST_TIMEOUT_SECONDS: "30"
secrets:
  environment:
    DATABASE_URL: postgresql+psycopg://affidava:***@postgres-primary:5432/affidava
    OPENAI_API_KEY: ${OPENAI_API_KEY}
    OIDC_ISSUER: https://login.microsoftonline.com/<tenant>/v2.0
    OIDC_AUDIENCE: api://affidava
    OIDC_JWKS_URL: https://login.microsoftonline.com/<tenant>/discovery/v2.0/keys
resources:
  requests:
    cpu: 500m
    memory: 1Gi
  limits:
    cpu: 2000m
    memory: 2Gi
backup:
  enabled: true
  schedule: "0 2 * * *"
hpa:
  enabled: true
serviceMonitor:
  enabled: true
  namespace: observability
networkPolicy:
  allowedCIDRs:
    - 10.0.0.0/8
```

Deploy:

```bash
helm upgrade --install affidava charts/affidava -f values-prod.yaml
```

Check readiness:

```bash
kubectl -n affidava get pods
kubectl -n affidava get svc affidava
kubectl -n affidava exec deploy/affidava -- curl -f http://localhost:8000/readyz
```

## Backups & Disaster Recovery

- **Postgres** – Enable WAL archiving and nightly logical backups. Document point-in-time recovery steps in your runbooks and test restores quarterly.
- **Vector index** – The `document_chunks` table is fully reconstructible from source documents. Keep source repositories in immutable storage and use the included `IndexService` to rebuild after a restore.
- **Secrets** – Store OIDC client secrets, OpenAI keys, and signing credentials in a secrets manager; rotate every 90 days or immediately on incident.

## Supply-Chain Integrity

- Container images are published with a Cosign signature and SLSA provenance. Verify with `cosign verify --certificate-identity-regexp affidava` before deploying.
- Generate an SBOM as part of release CI: `syft packages ghcr.io/affidava/affidava:0.2.0 -o spdx-json > sbom.json` and archive alongside release artifacts.
- Run Trivy or Grype scans in CI and fail builds on critical CVEs. Use the `make smoke` target post-build to ensure runtime integrity after dependency updates.
