# Affidava – Private Legal AI Copilot

[![CI](https://github.com/affidava/affidava/actions/workflows/ci.yml/badge.svg)](https://github.com/affidava/affidava/actions/workflows/ci.yml)
[![Code Quality](https://github.com/affidava/affidava/actions/workflows/code-quality.yml/badge.svg)](https://github.com/affidava/affidava/actions/workflows/code-quality.yml)

Affidava lets law firms deploy a secure, private legal AI copilot fully inside their own infrastructure. The stack ships with Retrieval Augmented Generation (RAG) search, Office add-ins for Word and Outlook, and pluggable LLM backends including local Ollama deployments and any OpenAI-compatible service.

## Features
- 🔐 API key protected FastAPI backend with structured logging and TLS support
- 📄 RAG over Postgres + pgvector using LlamaIndex
- 🧠 Bring-your-own LLM via Ollama or OpenAI-compatible APIs
- 🧾 Word task pane for precedent search, drafting, and email summarisation
- 📬 Outlook add-in for summarising email threads
- 🐳 Docker Compose stack for Postgres, Ollama, and the API service
- 🧪 Full test suite, type checking, linting, and formatting

## Quickstart

1. `cp .env.example .env`
2. `docker-compose up -d`
3. `python scripts/generate_dev_certs.py`
4. `python scripts/init_db.py`
5. `python scripts/load_sample_docs.py ./sample_docs`
6. Visit https://localhost:8000/health to confirm the API is running.
7. Side-load the Word add-in using `affidava/office/manifest.xml`.
8. Optional: enable the Outlook add-in by adding the manifest to Outlook.
9. Switch LLM providers by editing `.env` and restarting the API service.
10. See troubleshooting and security notes below.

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

Environment variables are documented in `.env.example`. Update the API key and certificate paths to match your deployment. To switch between providers, update `MODEL_PROVIDER`, `MODEL_NAME`, and `OPENAI_BASE_URL`/`OLLAMA_BASE_URL` as needed.

## Development Workflow

```bash
poetry install
poetry run uvicorn affidava.app:app --reload
```

Support scripts:
- `scripts/generate_dev_certs.py` – create self-signed TLS certificates for local testing.
- `scripts/init_db.py` – enable pgvector and create tables.
- `scripts/load_sample_docs.py` – load demo documents into the RAG index.

Run tests and checks:

```bash
poetry run pytest
poetry run mypy affidava
poetry run ruff check .
poetry run black --check .
```

## Office Add-ins

The Word task pane (`/office/taskpane`) provides quick actions to find precedents, draft advice, and summarise selected text. The Outlook add-in exposes a ribbon button that launches a task pane for summarising the current thread. Both add-ins call the `/chat` API using the configured API key.

Admin endpoints provide further observability and controls:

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

## Security Notes

- Every API call requires the `X-API-KEY` header.
- TLS is required in production; the included script only generates self-signed certificates for local use.
- Logs are structured JSON with correlation IDs and include audit events for sensitive actions.
- Responses include an Australian Government OAIC/ACSC-aligned disclosure banner: “AI-generated draft – review before client use.”

## Troubleshooting

- Ensure Docker Desktop has access to the directories containing this repo.
- The first run of Ollama will download the requested model; expect delays.
- If using an OpenAI-compatible provider, confirm the base URL and API key.
- Check `docker compose logs api` for structured logging output.

## License

MIT License. See `LICENSE` for details.
