"""Response generation pipeline."""

from __future__ import annotations

from typing import Iterable, Sequence

from ..core.config import settings
from ..core.logger import app_logger
from ..core.runtime import load_model_config, load_prompt_name
from ..db.models import DocumentChunk
from ..llm.client import get_llm_provider
from .prompts import load_prompt_definition

GUARD_MESSAGE = "Insufficient grounds to answer confidently from indexed materials."


def _format_guidelines(guidelines: Sequence[str]) -> str:
    return "\n".join(f"- {item}" for item in guidelines if item)


def _build_context(chunks: Sequence[DocumentChunk]) -> str:
    lines: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        metadata = chunk.metadata or {}
        title = metadata.get("source_title") or metadata.get("source") or chunk.document_id
        pinpoint = metadata.get("pinpoint") or f"chunk {metadata.get('chunk', idx)}"
        header = f"[{idx}] {title} — {pinpoint}"
        lines.append(f"{header}\n{chunk.content.strip()}")
    return "\n\n".join(lines)


def _sanitise_quote(text: str, limit: int = 200) -> str:
    snippet = text.strip().replace("\n", " ")
    return snippet[:limit]


def _assemble_sources(chunks: Sequence[DocumentChunk]) -> list[dict[str, str]]:
    sources: dict[tuple[str, str], dict[str, str]] = {}
    for chunk in chunks:
        metadata = chunk.metadata or {}
        doc_id = str(metadata.get("doc_id") or metadata.get("source") or chunk.document_id)
        title = metadata.get("source_title") or doc_id
        pinpoint = metadata.get("pinpoint") or f"chunk {metadata.get('chunk', 0)}"
        url_or_doc_id = metadata.get("url_or_doc_id") or doc_id
        quote_span = metadata.get("quote_span") or _sanitise_quote(chunk.content)
        key = (doc_id, pinpoint)
        if key in sources:
            continue
        sources[key] = {
            "doc_id": doc_id,
            "source_title": str(title),
            "pinpoint": str(pinpoint),
            "quote_span": _sanitise_quote(str(quote_span)),
            "url_or_doc_id": str(url_or_doc_id),
        }
    return list(sources.values())


def _build_messages(prompt_name: str, query: str, chunks: Sequence[DocumentChunk]) -> tuple[list[dict[str, str]], str, str]:
    prompt = load_prompt_definition(prompt_name)
    context = _build_context(chunks)
    system_sections = [
        prompt.system_preamble,
        "Drafting guidelines:",
        _format_guidelines(prompt.drafting_guidelines),
        f"Citation format: {prompt.citation_format}",
        f"Refusal policy: {prompt.refusal_policy}",
        "Answer using only the supplied context. If the context is insufficient, follow the refusal policy.",
    ]
    system_message = "\n".join(section for section in system_sections if section).strip()
    user_message = (
        f"User question:\n{query.strip()}\n\n"
        f"Supplied context:\n{context}\n\n"
        "Provide a polished legal answer referencing the context."
    )
    messages = [
        {"role": "system", "content": system_message},
        {"role": "user", "content": user_message},
    ]
    return messages, prompt.disclosure_text, prompt.version


class GeneratorService:
    """Generate answers from retrieved context."""

    async def generate(
        self, query: str, chunks: Iterable[DocumentChunk]
    ) -> dict[str, object]:
        """Generate a response from the LLM."""
        chunk_list = list(chunks)
        prompt_name = load_prompt_name()
        model_config = load_model_config()
        messages, disclosure_text, prompt_version = _build_messages(
            prompt_name, query, chunk_list
        )

        if not chunk_list:
            payload = {
                "answer": GUARD_MESSAGE,
                "sources": [],
                "disclosure": disclosure_text,
                "usage": {"total_tokens": 0},
                "latency_ms": 0.0,
                "provider": model_config.provider,
                "model": model_config.model,
                "prompt": {"name": prompt_name, "version": prompt_version},
                "guard": "NO_SOURCES",
            }
            app_logger.info(
                "generation_guard",
                extra={"guard": "NO_SOURCES", "prompt": prompt_name},
            )
            return payload

        provider = get_llm_provider()
        response = await provider.chat(
            messages,
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
        )
        answer = response.text.strip()
        sources_payload = _assemble_sources(chunk_list)
        payload = {
            "answer": answer,
            "sources": sources_payload,
            "disclosure": disclosure_text,
            "usage": response.usage,
            "latency_ms": response.latency_ms,
            "provider": model_config.provider,
            "model": model_config.model,
            "prompt": {"name": prompt_name, "version": prompt_version},
        }
        app_logger.info(
            "generated_response",
            extra={
                "latency_ms": response.latency_ms,
                "provider": model_config.provider,
                "model": model_config.model,
                "prompt": prompt_name,
            },
        )
        return payload
