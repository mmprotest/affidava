.PHONY: dev lint type test fmt ci openapi eval smoke

PYTHON ?= poetry run

DEV_HOST ?= 0.0.0.0
DEV_PORT ?= 8000
OPENAPI_OUTPUT ?= openapi.json

dev:
	$(PYTHON) uvicorn affidava.app:app --reload --host $(DEV_HOST) --port $(DEV_PORT)

lint:
	$(PYTHON) ruff check .
	$(PYTHON) black --check .

type:
	$(PYTHON) mypy affidava

test:
	$(PYTHON) pytest

fmt:
	$(PYTHON) black .
	$(PYTHON) ruff check --fix .

ci: lint type test eval

openapi:
	$(PYTHON) python -c "from pathlib import Path; from affidava.app import app; import json; Path('$(OPENAPI_OUTPUT)').write_text(json.dumps(app.openapi(), indent=2), encoding='utf-8'); print('Wrote OpenAPI schema to', Path('$(OPENAPI_OUTPUT)').resolve())"

eval:
        $(PYTHON) python eval/run_eval.py

smoke:
        $(PYTHON) python scripts/smoke_test.py
