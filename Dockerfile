# syntax=docker/dockerfile:1
FROM python:3.11-slim@sha256:REPLACE_WITH_REAL_DIGEST

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \ 
    && apt-get install -y --no-install-recommends build-essential libpq-dev \ 
    && apt-get clean \ 
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m appuser

WORKDIR /app

COPY pyproject.toml poetry.lock VERSION ./

RUN pip install --no-cache-dir poetry==1.7.1 \ 
    && poetry config virtualenvs.create false \ 
    && poetry install --only main --no-interaction --no-ansi \ 
    && pip uninstall -y poetry

COPY affidava /app/affidava
COPY config /app/config
COPY eval /app/eval
COPY docs /app/docs
COPY README.md CHANGELOG.md MIGRATION.md /app/

USER appuser

EXPOSE 8000

CMD ["uvicorn", "affidava.app:app", "--host", "0.0.0.0", "--port", "8000"]

