# Contributing

1. Install with `uv sync --all-packages --all-groups`.
2. Run `uv run pre-commit install`.
3. Add regression tests for behavior changes.
4. Preserve source spelling and attribution; never invent translations or data.
5. Dataset contributions must include metadata, schema, source, license review,
   provenance, validation, and change history.
6. Run `uv run ruff check .`, `uv run ruff format --check .`,
   `uv run pytest`, and `uv run reuse lint`.
7. Never submit credentials, personal identity data, or sensitive records.
