#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: bash tools/rename_affidava.sh [--apply]

Runs the Lexbox → Affidava migration tool. Without --apply the script performs
an annotated dry-run.
USAGE
}

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ ${1:-} == "--help" ]]; then
  usage
  exit 0
fi

APPLY=false
if [[ ${1:-} == "--apply" ]]; then
  APPLY=true
elif [[ $# -gt 0 ]]; then
  echo "Unknown argument: $1" >&2
  usage
  exit 1
fi

require_clean_tree() {
  if [[ -n "$(git status --porcelain)" ]]; then
    echo "Working tree must be clean before running the migration." >&2
    exit 1
  fi
}

require_main_branch() {
  local branch
  branch=$(git rev-parse --abbrev-ref HEAD)
  if [[ "$branch" != "main" ]]; then
    echo "Run the migration from the main branch (current: $branch)." >&2
    exit 1
  fi
}

check_python() {
  if ! command -v python3 >/dev/null 2>&1; then
    echo "python3 executable not found in PATH." >&2
    exit 1
  fi
  local version
  version=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
  local major=${version%%.*}
  local minor=${version#*.}
  if (( major < 3 || (major == 3 && minor < 10) )); then
    echo "Python 3.10+ is required (found $version)." >&2
    exit 1
  fi
}

require_main_branch
require_clean_tree
check_python

echo "[info] Running migration tool (dry-run by default)."
CMD=(python3 tools/affidava_migrate.py)
if [[ "$APPLY" == true ]]; then
  CMD+=(--apply)
fi
"${CMD[@]}"

after_apply() {
  if [[ ! -f pyproject.toml ]]; then
    return
  fi
  echo "[info] Building package via python -m build"
  python3 -m build
  if [[ -d tests ]]; then
    echo "[info] Running pytest"
    pytest -q
  fi
  local branch_name="rename/lexbox-to-affidava"
  echo "[next] Review git status and push the branch: git push -u origin ${branch_name}"
  if command -v gh >/dev/null 2>&1; then
    echo "[next] Create PR: gh pr create --fill --title \"Rename: Lexbox → Affidava\" --base main --head rename/lexbox-to-affidava"
  fi
}

if [[ "$APPLY" == true ]]; then
  after_apply
else
  echo "[info] Dry-run finished. Re-run with --apply to modify files."
fi
