"""Runtime configuration helpers for prompts and model selection."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .config import settings


@dataclass(slots=True)
class ModelRuntimeConfig:
    """Persisted runtime model configuration."""

    provider: str
    model: str
    base_url: str | None = None


def _runtime_dir() -> Path:
    """Return the directory used for runtime configuration files."""
    prompts_dir = Path(settings.prompts_dir)
    base = prompts_dir if prompts_dir.name != "prompts" else prompts_dir.parent
    return base if base != Path(".") else Path("config")


def get_runtime_prompt_path() -> Path:
    """Path to the runtime prompt file."""
    base = _runtime_dir()
    return base / ".runtime_prompt"


def get_runtime_model_path() -> Path:
    """Path to the runtime model file."""
    base = _runtime_dir()
    return base / ".runtime_model"


def _normalise_prompt_name(name: str) -> str:
    trimmed = name.strip()
    if trimmed.endswith(".yaml"):
        return trimmed[:-5]
    if trimmed.endswith(".yml"):
        return trimmed[:-4]
    return trimmed


def load_prompt_name() -> str:
    """Return the active prompt name, falling back to environment defaults."""
    path = get_runtime_prompt_path()
    if path.exists():
        value = path.read_text(encoding="utf-8").strip()
        if value:
            return _normalise_prompt_name(value)
    return _normalise_prompt_name(settings.prompt_name)


def store_prompt_name(name: str) -> str:
    """Persist the active prompt name and return the normalised value."""
    normalised = _normalise_prompt_name(name)
    path = get_runtime_prompt_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(normalised, encoding="utf-8")
    return normalised


def _default_model_base_url(provider: str) -> str:
    if provider == "openai":
        return settings.openai_base_url
    if provider == "ollama":
        return settings.ollama_base_url
    return ""


def load_model_config() -> ModelRuntimeConfig:
    """Load current model configuration with runtime overrides."""
    path = get_runtime_model_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            provider = (data.get("provider") or settings.model_provider).strip()
            model = (data.get("model") or settings.model_name).strip()
            base_url = data.get("base_url") or _default_model_base_url(provider)
            return ModelRuntimeConfig(provider=provider, model=model, base_url=base_url)
        except (json.JSONDecodeError, OSError, AttributeError, TypeError):
            # Fall back to defaults if the runtime file is malformed.
            pass
    provider = settings.model_provider
    return ModelRuntimeConfig(
        provider=provider,
        model=settings.model_name,
        base_url=_default_model_base_url(provider),
    )


def store_model_config(config: ModelRuntimeConfig) -> ModelRuntimeConfig:
    """Persist runtime model configuration."""
    path = get_runtime_model_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload: dict[str, Any] = {
        "provider": config.provider,
        "model": config.model,
        "base_url": config.base_url,
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return config
