# Notebook development

Each recipe contains `build.ipynb`, the human-facing authoring surface. The
canonical cell flow is:

1. **Load and validate** — `load_recipe` + `validate_recipe`.
2. **Parameters** — a `PARAMETERS` dict merged over recipe defaults.
3. **Run** — `run_recipe(recipe, parameters=PARAMETERS, offline=True)`.
4. **Inspect** — read `run-manifest.json` and sample `records.json`.
5. **Promote** — documented CLI step, never automatic.

## Executing notebooks

```bash
# Execute the notebook itself (requires the cookbook dependency group)
uv run --group cookbook bangladesh cookbook run bd.geography.divisions --notebook

# Or run the deterministic pipeline directly (no Jupyter needed)
uv run bangladesh cookbook run bd.geography.divisions --offline
```

Both paths call `bangladesh_cookbook.run_recipe`, so artifacts are identical.
Notebook execution uses `nbclient` with the recipe directory as the working
directory and the recipe's `execution.timeout_seconds` as the cell timeout.

## Rules for notebook authors

- Keep reusable logic in `transform.py`/`quality.py`, not in cells.
- Cells must run with `Path.cwd()` set to the recipe directory.
- Do not write to `datasets/` from a notebook; use `cookbook promote`.
- Pin `offline=True` unless the recipe intentionally exercises `download`.
