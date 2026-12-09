# Dataset Cookbook

The cookbook is a recipe-driven dataset generation layer for the Bangladesh
ecosystem. Each recipe pairs a machine-readable `recipe.yaml` with an
executable `build.ipynb` notebook, a reusable `transform.py` module, optional
`quality.py` checks, fixtures, and record schemas.

## Pipeline

```text
recipe.yaml ──► acquire source ──► transform.py ──► quality profiles
     │                                                    │
     │              build/cookbooks/<dataset-id>/        ▼
     │         records + dataset.json + run-manifest.json
     │                      │
     │            cookbook promote (explicit, reviewed)
     ▼                      ▼
 datasets/ ──► catalog build ──► bangladesh-data / SDK / API
```

Notebooks are the authoring interface; `transform.py` and the engine are the
reusable execution layer. `datasets/` remains the only published-data
destination.

## Commands

| Command | Purpose |
| ------- | ------- |
| `bangladesh cookbook list` | Discover recipes |
| `bangladesh cookbook show <id>` | Inspect a recipe |
| `bangladesh cookbook init <dataset-id>` | Scaffold from `_template` |
| `bangladesh cookbook validate [<id> \| --all]` | Validate recipe contracts |
| `bangladesh cookbook run <id> [--offline] [--notebook]` | Execute a recipe |
| `bangladesh cookbook report <id>` | Show run manifest and quality report |
| `bangladesh cookbook promote <id>` | Promote a validated staged dataset |

## Guarantees

- `run` writes only under `build/cookbooks/` (git-ignored build output).
- Every run produces `run-manifest.json` with recipe, source, parameter, and
  output SHA-256 checksums plus the git commit.
- `promote` refuses datasets whose validation reported errors and never
  overwrites an existing dataset without `--replace`.
- License status stays `pending_review`; promotion does not grant
  redistribution rights.
