#!/usr/bin/env bash
set -Eeuo pipefail
command -v uv >/dev/null 2>&1 || { echo "uv is required: https://docs.astral.sh/uv/" >&2; exit 1; }
uv lock
uv sync --all-packages --all-groups
uv run pre-commit install
echo "Workspace ready. Run: uv run pytest"
