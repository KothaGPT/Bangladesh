.PHONY: bootstrap test lint format typecheck reuse check build clean docs
bootstrap:
	uv lock
	uv sync --all-packages --all-groups
	uv run pre-commit install

test:
	uv run pytest --cov
lint:
	uv run ruff check .
format:
	uv run ruff format .
typecheck:
	uv run mypy --config-file .config/mypy.ini packages
reuse:
	uv run reuse lint
check: lint test typecheck reuse
build:
	uv build --package bangladesh-schema
	uv build --package bangladesh-data
	uv build --package bangladesh-sdk
	uv build --package bangladesh-catalog
	uv build --package bangladesh-search
	uv build --package bangladesh-cli
	uv build --package bangladesh-api
	uv build --package bangladesh-cookbook
docs:
	uv run mkdocs build --strict
clean:
	rm -rf .venv .pytest_cache .ruff_cache .mypy_cache .coverage htmlcov dist build site
