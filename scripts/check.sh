#!/usr/bin/env bash
set -Eeuo pipefail
uv run ruff check .
uv run mypy --config-file .config/mypy.ini packages
uv run pytest --cov
uv run reuse lint
