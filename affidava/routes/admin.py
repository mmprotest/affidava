"""Administrative routes secured via RBAC."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

from ..auth import require_user
from ..config import settings
from ..core import audit
from ..core.runtime import (
    ModelRuntimeConfig,
    load_model_config,
    load_prompt_name,
    store_model_config,
    store_prompt_name,
)
from ..llm.client import clear_provider_cache, get_llm_provider
from ..rag.prompts import load_prompt_definition

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_user("admin"))],
)

try:
    templates = Jinja2Templates(directory="affidava/templates")
except AssertionError:  # pragma: no cover - optional dependency missing
    templates = None


class SwitchPromptRequest(BaseModel):
    name: str = Field(..., description="Prompt name without extension")


class SwitchModelRequest(BaseModel):
    provider: str = Field(..., description="Provider identifier (ollama or openai)")
    model: str = Field(..., description="Model name")
    base_url: str | None = Field(None, description="Optional override base URL")


@router.get("/config")
async def get_config() -> dict[str, str | int | float]:
    """Return a subset of runtime configuration."""
    model_config = load_model_config()
    return {
        "model_provider": model_config.provider,
        "model_name": model_config.model,
        "embed_model": settings.embed_model,
        "top_k": settings.top_k,
    }


@router.get("/events")
async def recent_events(limit: int = Query(200, ge=1, le=1000)) -> dict[str, Any]:
    """Return recent audit events."""
    events = audit.read_recent_events(limit)
    return {"events": events, "limit": limit}


@router.get("/events/ui", response_class=HTMLResponse)
async def events_ui(request: Request) -> HTMLResponse:
    """Render a simple HTML viewer for audit events."""
    events = audit.read_recent_events(200)
    if templates is None:
        body = "<html><body><h1>Audit Events</h1><pre>{}</pre></body></html>".format(
            "\n".join(str(event) for event in events)
        )
        return HTMLResponse(content=body, status_code=200)
    return templates.TemplateResponse(
        "admin_events.html",
        {"request": request, "events": events},
    )


@router.get("/prompt")
async def get_prompt() -> dict[str, Any]:
    """Return the currently active prompt metadata."""
    prompt_name = load_prompt_name()
    definition = load_prompt_definition(prompt_name)
    return {
        "name": prompt_name,
        "version": definition.version,
        "system_preamble": definition.system_preamble,
        "drafting_guidelines": definition.drafting_guidelines,
        "disclosure_text": definition.disclosure_text,
        "citation_format": definition.citation_format,
        "refusal_policy": definition.refusal_policy,
    }


@router.post("/switch-prompt")
async def switch_prompt(payload: SwitchPromptRequest) -> dict[str, Any]:
    """Switch the active prompt at runtime."""
    try:
        definition = load_prompt_definition(payload.name)
    except FileNotFoundError as exc:  # pragma: no cover - clarity
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    normalised = store_prompt_name(definition.name)
    return {"prompt": {"name": normalised, "version": definition.version}}


@router.get("/model")
async def get_model() -> dict[str, Any]:
    """Return the active model configuration."""
    config = load_model_config()
    return {
        "provider": config.provider,
        "model": config.model,
        "base_url": config.base_url,
    }


@router.post("/switch-model")
async def switch_model(payload: SwitchModelRequest) -> dict[str, Any]:
    """Switch the active LLM provider/model at runtime."""
    provider = payload.provider.lower().strip()
    if provider not in {"ollama", "openai"}:
        raise HTTPException(status_code=400, detail="Unsupported provider")
    base_url = payload.base_url or (
        settings.ollama_base_url if provider == "ollama" else settings.openai_base_url
    )
    config = ModelRuntimeConfig(provider=provider, model=payload.model.strip(), base_url=base_url)
    store_model_config(config)
    clear_provider_cache()
    return {"model": {"provider": config.provider, "model": config.model, "base_url": config.base_url}}


@router.get("/ping-llm")
async def ping_llm() -> dict[str, Any]:
    """Perform a lightweight LLM request to confirm connectivity."""
    provider = get_llm_provider()
    messages = [
        {
            "role": "system",
            "content": "You are a health-check probe. Reply with 'OK'.",
        },
        {"role": "user", "content": "Respond with OK"},
    ]
    try:
        response = await provider.chat(messages, temperature=0.0, max_tokens=16)
    except Exception as exc:  # pragma: no cover - network failures
        raise HTTPException(status_code=503, detail="LLM probe failed") from exc
    return {
        "status": "ok",
        "latency_ms": response.latency_ms,
        "usage": response.usage,
    }
