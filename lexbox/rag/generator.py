"""Response generation pipeline."""

from __future__ import annotations

from typing import Iterable

from ..core.config import settings
from ..core.logger import app_logger
from ..db.models import DocumentChunk
from ..llm.client import get_llm_provider

DISCLOSURE = "AI-generated draft – review before client use."


def build_prompt(query: str, chunks: Iterable[DocumentChunk]) -> str:
    """Construct a prompt for the LLM."""
    context_text = "\n\n".join(chunk.content for chunk in chunks)
    prompt = (
        "You are Lexbox, a private legal assistant deployed within a law firm. "
        "Respond concisely with references to the provided context. "
        "If the answer is not in the context, state that and suggest next steps.\n"
        f"Context:\n{context_text}\n\nUser question: {query}\n"
        "Provide the answer followed by a brief list of sources."
    )
    return prompt


class GeneratorService:
    """Generate answers from retrieved context."""

    def __init__(self) -> None:
        self._provider = get_llm_provider()

    async def generate(self, query: str, chunks: Iterable[DocumentChunk]) -> dict[str, object]:
        """Generate a response from the LLM."""
        chunk_list = list(chunks)
        prompt = build_prompt(query, chunk_list)
        response = await self._provider.chat(prompt)
        answer = response.text.strip()
        payload = {
            "answer": f"{answer}\n\n{DISCLOSURE}",
            "sources": [chunk.metadata for chunk in chunk_list],
            "usage": response.usage,
            "latency_ms": response.latency_ms,
        }
        app_logger.info("generated_response", extra={"latency_ms": response.latency_ms})
        return payload
