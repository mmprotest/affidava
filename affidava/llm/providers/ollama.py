"""Ollama chat provider."""

from __future__ import annotations

import time
from typing import Sequence

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from ...core.logger import app_logger
from .base import BaseLLMProvider, LLMResponse


class OllamaProvider(BaseLLMProvider):
    """LLM provider using a local Ollama server."""

    def __init__(self, *, base_url: str, model: str) -> None:
        self._model = model
        self._client = httpx.AsyncClient(base_url=base_url, timeout=60.0)

    async def chat(
        self,
        messages: Sequence[dict[str, str]],
        *,
        temperature: float,
        max_tokens: int,
    ) -> LLMResponse:
        """Call the Ollama chat endpoint."""
        payload = {
            "model": self._model,
            "messages": list(messages),
            "options": {"temperature": temperature, "num_predict": max_tokens},
            "stream": False,
        }

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception_type(httpx.HTTPError),
            reraise=True,
        ):
            with attempt:
                start = time.perf_counter()
                response = await self._client.post("/api/chat", json=payload)
                response.raise_for_status()
                latency_ms = (time.perf_counter() - start) * 1000
                data = response.json()
                text = data.get("message", {}).get("content", "")
                usage = data.get("usage", {})
                app_logger.info(
                    "ollama_completion",
                    extra={"latency_ms": latency_ms, "provider": "ollama", "model": self._model},
                )
                return LLMResponse(text=text, usage=usage, latency_ms=latency_ms)
        raise RuntimeError("Ollama call failed")

    async def close(self) -> None:
        """Close HTTP client."""
        await self._client.aclose()
