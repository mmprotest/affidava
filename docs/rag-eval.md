# RAG Evaluation Harness

Affidava ships with a lightweight evaluation harness that exercises the retrieval and generation stack against a curated set of legal QA prompts. The harness is designed to run in two modes:

* **stub** (default) – No external services required. Metrics are computed against the static dataset and provide a deterministic smoke test suitable for CI.
* **live** – Executes the full Retriever and Generator services. This mode requires a running Postgres/pgvector database populated with reference material and an accessible LLM backend.

## Dataset

The dataset lives at `eval/data/legal_qa.jsonl` and contains 11 prompts that cover common legal workflows (NDA, MSA, DPA, SLA, etc.). Each row includes:

* `id` – stable identifier
* `question` – natural language prompt
* `expected_answer` – reference answer used for similarity scoring
* `reference_ids` – authoritative document identifiers used to measure citation accuracy and retrieval precision

You can extend the dataset by appending additional JSON lines that include the same fields.

## Running the harness

```bash
# stub mode (default)
python eval/run_eval.py

# live mode with explicit settings
EVAL_MODE=live \
EVAL_DATA_PATH=eval/data/legal_qa.jsonl \
EVAL_OUTPUT_PATH=eval/report.json \
EVAL_TOP_K=5 \
python eval/run_eval.py
```

The script writes a JSON report (defaults to `eval/report.json`) and prints aggregate metrics to stdout. Thresholds are controlled via:

* `EVAL_MIN_CORRECTNESS` (default `0.7`)
* `EVAL_MIN_FAITHFULNESS` (defaults to `settings.eval_min_faithfulness`)
* `EVAL_MIN_RETRIEVAL_PRECISION` (defaults to `settings.eval_min_retrieval_precision`)

The command exits with a non-zero status if any metric falls below its minimum. This behaviour is used by CI to gate pull requests.

## Integrating new cases

1. Add a new JSON line to `eval/data/legal_qa.jsonl` with the required fields.
2. If the ground-truth answer references new document identifiers, ensure the corpus ingested into Postgres matches the IDs in `reference_ids`.
3. Run `python eval/run_eval.py --mode live` to sanity check the pipeline.
4. Commit the updated dataset and, if thresholds need adjustment, document the rationale in `CHANGELOG.md`.

