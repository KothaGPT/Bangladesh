# Cookbook recipes

Machine-readable, executable dataset generation recipes. Each recipe lives in
`cookbooks/<domain>/<name>/` and contains a `recipe.yaml`, a `build.ipynb`
authoring notebook, a `transform.py` module, optional `quality.py` checks,
fixtures, and record schemas.

## Commands

```bash
uv run bangladesh cookbook list                 # discover recipes
uv run bangladesh cookbook show <id>            # inspect a recipe
uv run bangladesh cookbook validate --all       # validate recipes
uv run bangladesh cookbook run <id> --offline   # execute pipeline
uv run bangladesh cookbook run --all --offline  # execute every recipe
uv run bangladesh cookbook run <id> --notebook  # execute build.ipynb
uv run bangladesh cookbook report <id>          # show run manifest/report
uv run bangladesh cookbook promote <id>         # stage -> datasets/
```

## Rules

- Recipes never write directly into `datasets/`; they stage under
  `build/cookbooks/` and promotion is explicit.
- `source.access: fixture` runs fully offline; `manual` requires `--source`;
  `download` uses the allowlisted downloader and is blocked by `--offline`.
- Every run writes `run-manifest.json` (recipe, source, parameter, and output
  checksums) and `quality-report.json`.
- Datasets stay `pending_review` until a human approves source licensing.
