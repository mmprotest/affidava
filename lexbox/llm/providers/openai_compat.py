"""OpenAI-compatible chat provider."""

from __future__ import annotations

import time
from typing import Any

import httpx
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from ...core.config import settings
from ...core.logger import app_logger
from .base import BaseLLMProvider, LLMResponse


class OpenAICompatProvider(BaseLLMProvider):
    """Provider for OpenAI-compatible chat endpoints."""

    def __init__(self) -> None:
        headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
        self._client = httpx.AsyncClient(
            base_url=settings.openai_base_url,
            headers=headers,
            timeout=60.0,
        )

    async def chat(self, prompt: str) -> LLMResponse:
        """Call the chat completions endpoint."""
        payload = {
            "model": settings.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": settings.temperature,
            "max_tokens": settings.max_tokens,
        }

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception_type(httpx.HTTPError),
            reraise=True,
        ):
            with attempt:
                start = time.perf_counter()
                response = await self._client.post("/chat/completions", json=payload)
                response.raise_for_status()
                latency_ms = (time.perf_counter() - start) * 1000
                data = response.json()
                choices = data.get("choices", [])
                text = choices[0]["message"]["content"] if choices else ""
                usage = data.get("usage", {})
                app_logger.info(
                    "openai_completion",
                    extra={"latency_ms": latency_ms, "provider": "openai"},
                )
                return LLMResponse(text=text, usage=usage, latency_ms=latency_ms)
        raise RuntimeError("OpenAI call failed")

    async def close(self) -> None:
        """Close HTTP client."""
        await self._client.aclose()
