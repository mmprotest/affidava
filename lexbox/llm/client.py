"""LLM client factory."""

from __future__ import annotations

from functools import lru_cache

from ..core.config import settings
from ..core.runtime import ModelRuntimeConfig, load_model_config
from .providers.base import BaseLLMProvider
from .providers.ollama import OllamaProvider
from .providers.openai_compat import OpenAICompatProvider


def _provider_cache_key(config: ModelRuntimeConfig) -> tuple[str, str, str]:
    base_url = config.base_url or ""
    return (config.provider, config.model, base_url)


@lru_cache(maxsize=8)
def _provider_factory(provider: str, model: str, base_url: str) -> BaseLLMProvider:
    if provider == "ollama":
        return OllamaProvider(base_url=base_url or settings.ollama_base_url, model=model)
    if provider == "openai":
        return OpenAICompatProvider(
            base_url=base_url or settings.openai_base_url,
            model=model,
            api_key=settings.openai_api_key,
        )
    raise ValueError(f"Unsupported model provider: {provider}")


def get_llm_provider() -> BaseLLMProvider:
    """Return the configured LLM provider with runtime overrides."""
    config = load_model_config()
    key = _provider_cache_key(config)
    return _provider_factory(*key)


def clear_provider_cache() -> None:
    """Clear cached provider instances (used after runtime switches)."""
    _provider_factory.cache_clear()
