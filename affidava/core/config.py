"""Application configuration settings."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly typed application settings."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    model_provider: Literal["ollama", "openai"] = "ollama"
    openai_api_key: str = "changeme"
    openai_base_url: str = "https://api.openai.com/v1"
    ollama_base_url: str = "http://localhost:11434"
    model_name: str = "llama3.1:8b"
    embed_model: str = "all-minilm-l6-v2"
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/affidava"
    )
    api_key: str = "dev-affidava-key"
    ssl_cert_path: str = ".certs/dev.crt"
    ssl_key_path: str = ".certs/dev.key"
    log_level: str = "INFO"
    top_k: int = 5
    temperature: float = 0.2
    max_tokens: int = 1024
    rate_limit_rps: float = 3.0
    rate_limit_burst: int = 6
    audit_log_dir: str = "./.audits"
    prompts_dir: str = "./config/prompts"
    prompt_name: str = "legal_drafting.v1"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()


settings = get_settings()
