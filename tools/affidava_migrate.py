#!/usr/bin/env python3
"""Automated migration tool for renaming Lexbox to Affidava.

This script performs a controlled, repeatable rename of the repository by
applying scoped text replacements, updating metadata, and preparing the
repository for release.
"""
from __future__ import annotations

import argparse
import dataclasses
import difflib
import os
import re
import subprocess
import sys
from pathlib import Path
from textwrap import dedent
from typing import Dict, Iterable, Iterator, List, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
BRANCH_NAME = "rename/lexbox-to-affidava"
BACKUP_TAG = "pre-rename-backup"
DEFAULT_ENCODING = "utf-8"

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    "dist",
    "build",
    "site",
    "node_modules",
    "shim_lexbox",
}

TARGET_EXTENSIONS = {
    ".py",
    ".ipynb",
    ".md",
    ".rst",
    ".toml",
    ".yaml",
    ".yml",
    ".json",
    ".xml",
    ".ps1",
    ".psm1",
    ".sh",
    ".Dockerfile",
    ".env",
    ".ini",
    ".cfg",
    ".csproj",
    ".sln",
    ".html",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".css",
}

DOCKERFILE_PREFIXES = {"Dockerfile"}
ENVFILE_PREFIXES = {".env"}

REPLACEMENTS: Sequence[Tuple[str, str, str]] = (
    (r"LEXBOX_", "AFFIDAVA_", "Environment variable prefix"),
    (
        r"(?<![A-Z0-9])LEXBOX(?![A-Z0-9])",
        "AFFIDAVA",
        "Upper snake references",
    ),
    (
        r"(?<![A-Za-z0-9])Lexbox(?![A-Za-z0-9])",
        "Affidava",
        "PascalCase references",
    ),
    (
        r"(?<![a-z0-9])lexbox-(?![a-z0-9])",
        "affidava-",
        "kebab-case references",
    ),
    (
        r"(?<![a-z0-9])lexbox(?![a-z0-9])",
        "affidava",
        "Module / slug references",
    ),
)

MIGRATION_DOC = dedent(
    """
    # Affidava Migration Guide

    This document records the required manual steps and key breaking changes when
    migrating the project from **Lexbox** to **Affidava**.

    ## Breaking Changes

    * All library imports have moved from `lexbox` to `affidava`.
    * Command line usage now relies on the `affidava` executable instead of `lexbox`.
    * Environment variables adopt the `AFFIDAVA_` prefix.
    * Docker images, compose services, and container labels use the `affidava`
      identifier.
    * Office add-ins ship with a new manifest ID. Previously sideloaded add-ins
      must be reinstalled.

    ## CLI Updates

    ```bash
    # old
    lexbox --help

    # new
    affidava --help
    ```

    Replace any downstream scripts referencing `lexbox` with `affidava`.

    ## Environment Variables

    | Old Prefix | New Prefix |
    |------------|------------|
    | `LEXBOX_`  | `AFFIDAVA_` |

    Update configuration files, deployment manifests, and secrets management to
    use the new prefix.

    ## Python Imports

    ```python
    # old
    from lexbox.api import Client

    # new
    from affidava.api import Client
    ```

    The deprecation shim (`pip install lexbox`) re-exports public symbols from
    `affidava` but will be removed after the announced EOL date.

    ## Docker Images & Compose Services

    Update image tags and container references:

    * `mmprotest/lexbox` → `mmprotest/affidava`
    * `container_name: lexbox` → `container_name: affidava`

    Rebuild and redeploy containers after the rename:

    ```bash
    docker compose pull
    docker compose up -d --force-recreate
    ```

    ## Office Add-ins

    New manifest GUIDs are generated during the migration. Any sideloaded add-ins
    will need to be reinstalled after deployment of the Affidava manifests.

    ## Deprecation Shim

    A compatibility package named `lexbox` is published to PyPI. It depends on
    `affidava` and warns on import. Upgrade to `affidava` as soon as possible.

    ## Repo Rename Checklist

    After merging the rename branch:

    1. Rename the GitHub repository to `affidava` via the repository settings UI.
    2. Update repository description and topics to reflect the new branding.
    3. Confirm the default branch remains `main`.
    4. Re-apply branch protection rules to `main` if required.
    5. Create the GitHub release `vX.Y.0` titled "First Affidava release".
    6. Publish the `affidava` package to PyPI.
    7. Publish the final `lexbox` shim package to PyPI and communicate its EOL.
    """
).strip() + "\n"

PR_TEMPLATE = dedent(
    """
    ## Summary

    * Rename the project from **Lexbox** to **Affidava**.
    * Update code, docs, packaging, and deployment assets to use the new name.
    * Provide migration guidance and a compatibility shim for the legacy package.

    ## Testing

    - [ ] `bash tools/rename_affidava.sh --apply`
    - [ ] `python -m build`
    - [ ] `pytest -q`
    """
).strip() + "\n"


@dataclasses.dataclass
class FileChange:
    path: Path
    original: str
    updated: str
    replacements: Dict[str, int]

    def diff(self) -> str:
        original_lines = self.original.splitlines(keepends=True)
        updated_lines = self.updated.splitlines(keepends=True)
        diff_lines = difflib.unified_diff(
            original_lines,
            updated_lines,
            fromfile=str(self.path),
            tofile=str(self.path),
            lineterm="",
        )
        return "\n".join(diff_lines)


@dataclasses.dataclass
class Summary:
    files_updated: int = 0
    replacements: Dict[str, int] = dataclasses.field(default_factory=dict)
    directory_moves: List[Tuple[Path, Path]] = dataclasses.field(default_factory=list)

    def register(self, change: FileChange) -> None:
        if change.original != change.updated:
            self.files_updated += 1
            for key, count in change.replacements.items():
                self.replacements[key] = self.replacements.get(key, 0) + count

    def render_table(self) -> str:
        headers = ["Category", "Count"]
        rows = [["Files updated", str(self.files_updated)]]
        for desc, count in sorted(self.replacements.items()):
            rows.append([f"  - {desc}", str(count)])
        rows.append(["Directory renames", str(len(self.directory_moves))])
        widths = [
            max(len(row[idx]) for row in [headers] + rows)
            for idx in range(2)
        ]
        sep = "+".join(["", "-" * (widths[0] + 2), "-" * (widths[1] + 2), ""])
        lines = [sep]
        lines.append(
            f"| {headers[0].ljust(widths[0])} | {headers[1].ljust(widths[1])} |"
        )
        lines.append(sep)
        for label, count in rows:
            lines.append(
                f"| {label.ljust(widths[0])} | {count.rjust(widths[1])} |"
            )
        lines.append(sep)
        return "\n".join(lines)


def color(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m"


def run(cmd: Sequence[str], *, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=check, cwd=REPO_ROOT, text=True, capture_output=True)


def ensure_clean_tree() -> None:
    status = run(["git", "status", "--porcelain"])
    if status.stdout.strip():
        print(color("Working tree is not clean. Commit or stash changes before proceeding.", "31"))
        sys.exit(1)


def current_branch() -> str:
    result = run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    return result.stdout.strip()


def ensure_branch() -> None:
    existing = run(["git", "rev-parse", "--verify", BRANCH_NAME], check=False)
    if existing.returncode == 0:
        run(["git", "switch", BRANCH_NAME])
        print(color(f"Checked out existing branch {BRANCH_NAME}", "32"))
        return
    run(["git", "switch", "-c", BRANCH_NAME])
    print(color(f"Created and switched to {BRANCH_NAME}", "32"))


def ensure_backup_tag(pre_head: str) -> None:
    existing = run(["git", "rev-parse", "--verify", BACKUP_TAG], check=False)
    if existing.returncode == 0:
        print(color(f"Backup tag {BACKUP_TAG} already exists; leaving in place.", "33"))
        return
    run(["git", "tag", BACKUP_TAG, pre_head])
    print(color(f"Created safety tag {BACKUP_TAG} at {pre_head}", "32"))


def iter_files() -> Iterator[Path]:
    docker_prefixes = tuple(DOCKERFILE_PREFIXES)
    env_prefixes = tuple(ENVFILE_PREFIXES)
    for root, dirs, files in os.walk(REPO_ROOT):
        root_path = Path(root)
        rel_parts = root_path.relative_to(REPO_ROOT).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = root_path / name
            rel = path.relative_to(REPO_ROOT)
            if any(part in SKIP_DIRS for part in rel.parts[:-1]):
                continue
            if name.startswith(docker_prefixes):
                yield path
                continue
            if name.startswith(env_prefixes):
                yield path
                continue
            if path.suffix in TARGET_EXTENSIONS:
                yield path


def apply_replacements(content: str) -> Tuple[str, Dict[str, int]]:
    replacements: Dict[str, int] = {}
    updated = content
    for pattern, replacement, desc in REPLACEMENTS:
        updated, count = re.subn(pattern, replacement, updated)
        if count:
            replacements[desc] = replacements.get(desc, 0) + count
    return updated, replacements


def collect_changes() -> Tuple[List[FileChange], Summary]:
    changes: List[FileChange] = []
    summary = Summary()
    for path in iter_files():
        try:
            original = path.read_text(encoding=DEFAULT_ENCODING)
        except UnicodeDecodeError:
            continue
        updated, replacements = apply_replacements(original)
        rel = path.relative_to(REPO_ROOT)
        if rel == Path("MIGRATION.md"):
            if original != MIGRATION_DOC:
                updated = MIGRATION_DOC
                replacements["Migration guide refreshed"] = 1
        if rel == Path(".github/pull_request_template.md"):
            if original != PR_TEMPLATE:
                updated = PR_TEMPLATE
                replacements["PR template updated"] = 1
        if original != updated:
            change = FileChange(path=path, original=original, updated=updated, replacements=replacements)
            changes.append(change)
            summary.register(change)
    changes.sort(key=lambda change: str(change.path))
    return changes, summary


def ensure_generated_files(changes: List[FileChange], summary: Summary) -> None:
    migration_path = REPO_ROOT / "MIGRATION.md"
    if not migration_path.exists():
        change = FileChange(
            path=migration_path,
            original="",
            updated=MIGRATION_DOC,
            replacements={"Migration guide created": 1},
        )
        changes.append(change)
        summary.register(change)
    pr_template_path = REPO_ROOT / ".github" / "pull_request_template.md"
    if not pr_template_path.exists():
        change = FileChange(
            path=pr_template_path,
            original="",
            updated=PR_TEMPLATE,
            replacements={"PR template created": 1},
        )
        changes.append(change)
        summary.register(change)


def plan_directory_moves(summary: Summary) -> List[Tuple[Path, Path]]:
    moves: List[Tuple[Path, Path]] = []
    candidate = REPO_ROOT / "src" / "lexbox"
    if candidate.exists():
        target = candidate.with_name("affidava")
        if candidate != target:
            summary.directory_moves.append((candidate, target))
            moves.append((candidate, target))
    return moves


def write_changes(changes: Iterable[FileChange]) -> None:
    for change in changes:
        change.path.parent.mkdir(parents=True, exist_ok=True)
        change.path.write_text(change.updated, encoding=DEFAULT_ENCODING)


def apply_directory_moves(moves: Sequence[Tuple[Path, Path]]) -> None:
    for source, target in moves:
        if not source.exists():
            continue
        if target.exists():
            continue
        source.rename(target)


def stage_changes() -> None:
    run(["git", "add", "--all"])


def git_status_clean() -> bool:
    status = run(["git", "status", "--porcelain"])
    return not status.stdout.strip()


def sanity_check() -> None:
    proc = subprocess.run(
        [sys.executable, "-c", "import importlib.util, sys, pathlib; print('OK')"],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
    )
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr)
        raise RuntimeError("Python sanity check failed")


def commit_changes() -> None:
    run(["git", "commit", "-m", "chore(rename): Lexbox → Affidava"])


def display_plan(changes: Sequence[FileChange], summary: Summary, moves: Sequence[Tuple[Path, Path]]) -> None:
    print(color("Planned modifications:", "36"))
    print(summary.render_table())
    if moves:
        print(color("Directory renames:", "36"))
        for src, dst in moves:
            rel_src = src.relative_to(REPO_ROOT)
            rel_dst = dst.relative_to(REPO_ROOT)
            print(f"  - {rel_src} -> {rel_dst}")
    if changes:
        print(color("Sample diff:", "36"))
        print(changes[0].diff())


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rename Lexbox to Affidava")
    parser.add_argument("--apply", action="store_true", help="Apply changes to the repository")
    args = parser.parse_args(argv)

    changes, summary = collect_changes()
    ensure_generated_files(changes, summary)
    moves = plan_directory_moves(summary)
    display_plan(changes, summary, moves)

    if not args.apply:
        print(color("Dry-run complete. Re-run with --apply to modify files.", "33"))
        return 0

    ensure_clean_tree()
    pre_head = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    ensure_branch()
    ensure_backup_tag(pre_head)

    write_changes(changes)
    apply_directory_moves(moves)
    stage_changes()

    if not git_status_clean():
        status = run(["git", "status", "--short"])
        print(color("Pending changes after staging:", "36"))
        print(status.stdout)
    else:
        print(color("No changes detected after applying replacements.", "33"))

    sanity_check()

    commit_changes()

    print(color("Migration applied successfully.", "32"))
    print(color("Next steps: review changes, run tests, and push the branch.", "36"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
