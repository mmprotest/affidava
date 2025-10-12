"""Ensure no legacy brand references linger in the repository."""
from __future__ import annotations

import pathlib


_SKIP_DIR_NAMES = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
}

_TARGET = "lex" + "box"


def _iter_repo_files() -> list[pathlib.Path]:
    root = pathlib.Path(__file__).resolve().parents[1]
    files: list[pathlib.Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in _SKIP_DIR_NAMES for part in path.parts):
            continue
        files.append(path)
    return files


def test_no_legacy_brand_mentions() -> None:
    offending: list[pathlib.Path] = []
    for file_path in _iter_repo_files():
        lowered_name = file_path.name.lower()
        if _TARGET in lowered_name:
            offending.append(file_path)
            continue
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            # Ignore files we cannot read (e.g. permissions) since they are not expected
            # to contain user-editable strings.
            continue
        if _TARGET in content.lower():
            offending.append(file_path)
    assert not offending, f"Found legacy brand references in: {offending}"
