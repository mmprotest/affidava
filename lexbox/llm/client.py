"""LLM client factory."""

from __future__ import annotations

from functools import lru_cache

from ..core.config import settings
from .providers.base import BaseLLMProvider
from .providers.ollama import OllamaProvider
from .providers.openai_compat import OpenAICompatProvider


@lru_cache(maxsize=1)
def get_llm_provider() -> BaseLLMProvider:
    """Return the configured LLM provider."""
    if settings.model_provider == "ollama":
        return OllamaProvider()
    if settings.model_provider == "openai":
        return OpenAICompatProvider()
    raise ValueError(f"Unsupported model provider: {settings.model_provider}")
