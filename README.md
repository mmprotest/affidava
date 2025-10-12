# Affidava – Private Legal AI Copilot

[![CI](https://github.com/affidava/affidava/actions/workflows/ci.yml/badge.svg)](https://github.com/affidava/affidava/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/mmprotest/affidava)](https://github.com/mmprotest/affidava/releases)
[![License](https://img.shields.io/github/license/mmprotest/affidava)](LICENSE)

### Quality

> TODO: Add coverage reporting (pytest --cov) and a Codecov/Coveralls badge once wired.

Affidava lets law firms deploy a secure, private legal AI copilot fully inside their own infrastructure. The stack ships with Retrieval Augmented Generation (RAG) search, Office add-ins for Word and Outlook, and pluggable LLM backends including local Ollama deployments and any OpenAI-compatible service.

![Affidava demo](assets/demo.gif)

## Features
- 🔐 OIDC-backed FastAPI backend with role-based access control, rate limiting, and request ID correlation
- 📄 RAG over Postgres + pgvector using LlamaIndex
- 🧠 Bring-your-own LLM via Ollama or OpenAI-compatible APIs
- 🧾 Word task pane for precedent search, drafting, and email summarisation
- 📬 Outlook add-in for summarising email threads
- 📈 Prometheus metrics, OpenTelemetry tracing, structured log redaction, and hardened Docker/Helm packaging
- 🐳 Docker Compose stack for Postgres, Ollama, and the API service
- 🧪 Full test suite, type checking, linting, and formatting

## Quickstart

1. `cp .env.example .env`
2. `python scripts/generate_dev_certs.py`
3. `docker compose up -d`
4. `python scripts/init_db.py`
5. `python scripts/load_sample_docs.py ./sample_docs`
6. `make smoke` – runs a non-destructive end-to-end probe that loads the bundled sample documents into an in-memory retriever, patches in a deterministic LLM stub, calls `/chat`, and asserts that at least one citation is returned.
7. Visit https://localhost:8000/livez to confirm the API is running and https://localhost:8000/readyz for dependency health.
8. Open the interactive API docs: https://localhost:8000/docs
9. Side-load the Word add-in using `affidava/office/manifest.xml`.
10. Optional: enable the Outlook add-in by adding the manifest to Outlook.
11. Switch LLM providers by editing `.env` and restarting the API service.
12. See troubleshooting and security notes below. Additional documentation lives in [`docs/`](docs/).

## 60-second demo

1. Load the bundled precedent snippets: `python scripts/load_sample_docs.py ./sample_docs`.
2. Ask Affidava for a precedent answer:
   ```bash
   curl -k -X POST https://localhost:8000/chat \
     -H "X-API-KEY: dev-affidava-key" \
     -H "Content-Type: application/json" \
     -d '{"query": "Summarise the supplier payment obligations."}'
   ```
3. In Word, open the Affidava task pane, choose **Draft Advice**, and let the add-in drop the answer and numbered citations straight into your document.
4. Paste an email thread into the Outlook task pane and hit **Summarize Thread**; copy the bullet summary into a reply with one click.
5. Monitor activity in real time at https://localhost:8000/admin/events/ui (requires the API key header).

## Configuration

Environment variables are documented in `.env.example`. Update OIDC and database credentials before deploying. To switch between providers, update `MODEL_PROVIDER`, `MODEL_NAME`, and `OPENAI_BASE_URL`/`OLLAMA_BASE_URL` as needed. See [`docs/auth.md`](docs/auth.md) for end-to-end identity setup guidance.

## Development Workflow

```bash
poetry install
make dev
```

Support scripts:
- `scripts/generate_dev_certs.py` – create self-signed TLS certificates for local testing.
- `scripts/init_db.py` – enable pgvector and create tables.
- `scripts/load_sample_docs.py` – load demo documents into the RAG index.
- `make openapi` – dump the OpenAPI schema to `openapi.json`.
- `make eval` – run the legal QA evaluation harness.

Run tests and checks:

```bash
make lint
make type
make test
make eval
```

## Office Add-ins

The Word task pane (`/office/taskpane`) provides quick actions to find precedents, draft advice, and summarise selected text. The Outlook add-in exposes a ribbon button that launches a task pane for summarising the current thread. Both add-ins call the `/chat` API using the configured API key.

Administrative endpoints are disabled by default when `ENVIRONMENT=prod` and can be re-enabled explicitly via `ENABLE_ADMIN_ROUTES=true` for break-glass situations. When enabled they provide:

- `/admin/events/ui` – auto-refreshing audit event viewer.
- `/admin/prompt` / `/admin/switch-prompt` – inspect and toggle between versioned prompt YAMLs without redeploying.
- `/admin/model` / `/admin/switch-model` – swap between Ollama and OpenAI-compatible backends at runtime.
- `/admin/ping-llm` – run a quick health-check call against the current LLM.

## Model matrix

| Capability            | Ollama (self-hosted)            | OpenAI-compatible endpoint            |
|-----------------------|---------------------------------|---------------------------------------|
| Setup                 | `docker compose` service        | API key + base URL in `.env`          |
| Latency               | Low once model is loaded locally| Dependent on provider/network         |
| Cost model            | Infrastructure only             | Pay-per-token billed by provider      |
| Feature parity        | Great for on-prem experiments   | Access to proprietary models/features |
| Best suited for       | Air-gapped or GPU-enabled sites | Firms needing SaaS scale or GPT-4 era |

## Security, Compliance & Operations

- Production deployments must use OIDC. Starting with `ENVIRONMENT=prod`, the application refuses to boot unless `AUTH_MODE=oidc` and an identity provider is configured. API key access is limited to non-production environments for local testing.
- `/admin/*` endpoints are suppressed in production builds unless `ENABLE_ADMIN_ROUTES=true` is provided. Pair this with IdP roles mapped to `admin`, `user`, and `read_only` for least-privilege access.
- Structured logs flow through a regex-based redaction filter that scrubs obvious email addresses, matter IDs, and similar tokens before emitting JSON. Audit events hash API keys, record only query previews, and can be shunted to WORM storage for compliance.
- Rate limiting is enforced per principal using a token bucket (defaults configurable via `RATE_LIMIT_RPS` and `RATE_LIMIT_BURST`). HTTP 429s are surfaced in metrics.
- TLS remains mandatory in production—see [`docs/deploy-helm.md`](docs/deploy-helm.md) for ingress annotations, HSTS, and certificate rotation guidance. Local certificates from `scripts/generate_dev_certs.py` are strictly for development.
- [`SECURITY.md`](SECURITY.md) now documents threat models, key rotation cadences, and supply-chain practices (SBOM generation, container signing, dependency scanning).
- [`docs/observability.md`](docs/observability.md) and the new [`docs/operations-playbook.md`](docs/operations-playbook.md) explain log retention, audit streaming, backup/restore, and data-erasure workflows aligned with OAIC/ACSC expectations.
- [`docs/office-deploy.md`](docs/office-deploy.md) covers the add-in CSP, token storage/renewal in Office.js, and handling authentication failures mid-draft.

## Evaluation & Quality Gates

- `make eval` executes the legal QA harness across curated prompts and reports answer correctness, citation faithfulness, and retrieval precision. Thresholds default to 0.7/0.75/0.6 respectively and fail the run if regressions are detected.
- Evaluation reports (JSON) capture per-sample citations, retrieved passages, and expected answers. Use them to spot hallucinations before shipping prompt/model changes.
- The new `make smoke` target exercises the full stack with a deterministic LLM stub to guarantee citation rendering works end-to-end without depending on external providers.

## Further Reading

- [Authentication setup](docs/auth.md)
- [Observability and telemetry](docs/observability.md)
- [Architecture overview](docs/architecture.md)
- [Operations playbook](docs/operations-playbook.md)
- [Helm deployment guide](docs/deploy-helm.md)
- [RAG evaluation harness](docs/rag-eval.md)
- [Office add-in deployment](docs/office-deploy.md)

## Troubleshooting

- Ensure Docker Desktop has access to the directories containing this repo.
- The first run of Ollama will download the requested model; expect delays.
- If using an OpenAI-compatible provider, confirm the base URL and API key.
- Check `docker compose logs api` for structured logging output.

## License

MIT License. See `LICENSE` for details.
