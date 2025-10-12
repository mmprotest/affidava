# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]
### Added
- Production guardrails enforcing OIDC in `ENVIRONMENT=prod`, disabling admin routes by default, and documenting hardened operations.
- Regex-based log redaction filter with tests plus extended observability guidance on trace sampling and audit streaming.
- `make smoke` end-to-end probe with deterministic LLM stub, in-memory sample-doc retriever, and citation assertions.
- Architecture overview and operations playbook documentation to support day-2 workflows, along with expanded SECURITY policy.
- MIT license file and README updates covering evaluation metrics, compliance posture, and admin route guidance.

### Changed
- Auth documentation now specifies token rotation, Office add-in SSO flows, and production-only OIDC enforcement.
- Helm deployment guide elaborates on secret management, backups, and supply-chain verification steps.
- Office add-in deployment guide tightened CSP example and operational checklists for token refresh/offline handling.

### Fixed
- Added automated tests for configuration guardrails and log redaction to prevent regressions around security posture.

## [0.2.0] - 2024-05-01
### Added
- OIDC authentication with RBAC enforcement and legacy API key deprecation headers.
- Request ID middleware with per-request timeouts, Prometheus metrics, and OpenTelemetry exporters.
- `/livez` and `/readyz` health endpoints plus tests.
- Helm chart for production deployments with hardened security defaults.
- Evaluation harness (`eval/run_eval.py`) and curated legal QA dataset.
- GitHub Actions CI pipeline (lint, type, test, docs, security, eval, docker) and Dependabot updates.
- Makefile helpers for developer workflows and OpenAPI generation.
- Documentation for authentication, observability, Helm deployment, RAG evaluation, and Office add-in operations.
- SECURITY policy, CODEOWNERS, and PR template to codify operational processes.

### Changed
- Dockerfile hardened to use pinned base image, non-root user, and minimal runtime footprint.
- README and environment examples updated with observability, OIDC, and Helm guidance.
- Default version bumped to 0.2.0 with bumpversion configuration.

### Deprecated
- `/health` endpoint retained for compatibility but marked deprecated in favor of `/livez` and `/readyz`.
- API key authentication marked for removal; see `docs/auth.md` for migration guidance.

### Security
- Added Trivy scanning in CI and guidance for reporting vulnerabilities.

