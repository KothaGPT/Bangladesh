# Dataset Cookbook template

This directory is the starting point for a new dataset recipe. Create a real
recipe with:

```bash
uv run bangladesh cookbook init bd.domain.dataset
```

A recipe consists of:

| File | Purpose |
| ---- | ------- |
| `recipe.yaml` | Machine-readable recipe contract (validated against `cookbooks/schemas/recipe.schema.json`) |
| `build.ipynb` | Human-facing notebook that calls `bangladesh_cookbook.run_recipe` |
| `transform.py` | Pure transformation from source rows to canonical records |
| `quality.py` | Optional recipe-specific quality checks |
| `fixtures/` | Offline source snapshots for deterministic runs |
| `schemas/` | Optional JSON Schemas for generated records |
| `tests/` | Unit tests for `transform.py` |

See `docs/cookbooks/` for the full authoring guide.
