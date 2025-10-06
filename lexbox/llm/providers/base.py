"""Base classes for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping, Sequence


@dataclass
class LLMResponse:
    """Normalised LLM response."""

    text: str
    usage: Mapping[str, Any]
    latency_ms: float


class BaseLLMProvider(ABC):
    """Abstract interface for providers."""

    @abstractmethod
    async def chat(
        self,
        messages: Sequence[dict[str, str]],
        *,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        """Execute a chat completion request."""
        raise NotImplementedError
