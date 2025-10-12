"""Prompt loading utilities."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from ..core.config import settings


@dataclass(slots=True)
class PromptDefinition:
    """Structured prompt definition loaded from YAML."""

    name: str
    version: str
    system_preamble: str
    drafting_guidelines: list[str]
    disclosure_text: str
    citation_format: str
    refusal_policy: str


def _resolve_prompt_path(name: str) -> Path:
    base = Path(settings.prompts_dir)
    if not base.exists():
        raise FileNotFoundError(f"Prompts directory not found: {base}")
    filename = name if name.endswith(('.yaml', '.yml')) else f"{name}.yaml"
    return (base / filename).resolve()


@lru_cache(maxsize=32)
def load_prompt_definition(name: str) -> PromptDefinition:
    """Load the prompt definition from disk."""
    path = _resolve_prompt_path(name)
    with path.open("r", encoding="utf-8") as handle:
        data: dict[str, Any] = yaml.safe_load(handle)
    version = str(data.get("version", "unspecified"))
    system_preamble = str(data.get("system_preamble", "")).strip()
    drafting_guidelines = [str(item) for item in data.get("drafting_guidelines", [])]
    disclosure_text = str(data.get("disclosure_text", "")).strip()
    citation_format = str(data.get("citation_format", "")).strip()
    refusal_policy = str(data.get("refusal_policy", "")).strip()
    return PromptDefinition(
        name=name if name.endswith(('.yaml', '.yml')) else name,
        version=version,
        system_preamble=system_preamble,
        drafting_guidelines=drafting_guidelines,
        disclosure_text=disclosure_text,
        citation_format=citation_format,
        refusal_policy=refusal_policy,
    )
