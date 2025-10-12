# Security Policy

Affidava is designed for regulated legal environments. This document summarises operational expectations, configuration hardening, and how to engage with the security team.

## Supported Versions

We actively support the latest minor release. Security fixes are back-ported to the previous minor for 90 days to allow controlled rollouts. Older versions may continue to function but will not receive patches.

## Reporting a Vulnerability

Email [security@affidava.example](mailto:security@affidava.example) with:

- Impact assessment and reproduction steps
- Affected version/commit and deployment topology (if known)
- Proof-of-concept or logs/screenshots

Encrypt sensitive reports with our PGP key (fingerprint shared on request). We acknowledge within two business days and provide weekly status updates until resolution.

## Coordinated Disclosure

We request coordinated disclosure. Do not publish details until a fix is released or we mutually agree on a timeline. Credits are provided in the changelog unless anonymity is requested.

## Threat Model Overview

- **Actors** – Internal lawyers, knowledge managers, IT administrators, and potentially malicious insiders/external attackers.
- **Assets** – Client matter data, precedent libraries, authentication tokens, and audit logs.
- **Entry points** – `/chat`, `/index`, Office add-in task panes, administrative endpoints, and Kubernetes ingress.

## Authentication & Authorisation

- `ENVIRONMENT=prod` enforces `AUTH_MODE=oidc`; API key authentication is blocked in production deployments.
- RBAC aligns with IdP groups mapped to `admin`, `user`, and `read_only`. Administrative routes are disabled by default in production and require `ENABLE_ADMIN_ROUTES=true` for break-glass access.
- Tokens must be rotated every 24 hours. Configure your IdP to publish JWKS updates at least daily and monitor for signing-key revocations.
- Office add-ins use Office.js SSO and store tokens in volatile memory only. Tokens are refreshed five minutes prior to expiry and revoked when the host application closes.

## Transport & Session Security

- TLS 1.2+ is mandatory. Enable HSTS (minimum 6 months) and TLS stapling at the ingress controller.
- Cookies are `Secure`, `HttpOnly`, and `SameSite=Strict`. The add-in uses bearer tokens instead of cookies to avoid CSRF exposure.
- Configure reverse proxies to enforce rate limits and IP allow-lists on `/chat`, `/admin`, and `/metrics`.

## Logging, Audit, and Data Leakage Prevention

- Structured JSON logs run through a regex-based redaction filter that scrubs email addresses and matter IDs. Custom patterns can be added via `LOG_REDACTION_PATTERN` (planned) to meet firm-specific DLP needs.
- Audit files live under `AUDIT_LOG_DIR`. Ship them to immutable storage (S3 Object Lock / Azure Blob immutability) with a 7-year retention policy unless superseded by client contracts.
- Apply DLP scanners prior to exporting traces/logs to third-party SaaS platforms. Mask or drop fields flagged as containing PII/privileged material.

## Data Retention & Erasure

- Client content remains in Postgres/pgvector until explicitly removed. Use `scripts/purge_documents.py` (coming soon) or run `DELETE` queries scoped by `doc_id` to honour right-to-erasure requests.
- Configure database backups with a maximum 30-day retention window unless longer storage is contractually required. Document restoration workflows in the operations playbook.
- Search indices are regenerated from canonical document stores; ensure those stores respect client destruction schedules.

## Supply Chain & Build Integrity

- Docker images are pinned to digests and published with Cosign signatures plus SLSA provenance metadata. Verify signatures prior to deployment.
- Release pipelines generate SBOMs (Syft) and run Trivy/Grype scans. Critical CVEs fail the build.
- Dependencies are managed via Poetry with lockfiles committed to the repo. Renovate/Bot automation is configured to open weekly updates with evaluation runs (`make eval` + `make smoke`).

## Incident Response

- High-severity incidents trigger a 24/7 on-call rotation. Contact security@affidava.example or the phone number listed in your support contract.
- We maintain runbooks for credential rotation, database failover, and vector index rebuilds—see [`docs/operations-playbook.md`](docs/operations-playbook.md).
- Post-incident reports (PIRs) are shared with affected customers within five business days.
