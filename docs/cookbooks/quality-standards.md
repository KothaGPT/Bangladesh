# Quality standards

Generated datasets pass through layered checks before promotion.

## Structural

`recipe.yaml` is validated against `cookbooks/schemas/recipe.schema.json`;
referenced transform modules, fixtures, notebooks, and record schemas must
exist inside the recipe directory.

## Data integrity

The `generic` profile checks unique non-empty `id` values, non-empty
`name_en`/`name_bn` text, and Unicode NFC normalization. The
`administrative_geography` profile additionally checks `type`, resolves
`parent_id` against a configured `parent_dataset` published under
`datasets/`, and detects cycles for self-contained hierarchies.

## Localization

`name_bn` values are expected to contain Bengali script when the `language`
parameter includes `bn`. Normalization never translates; missing
translations stay missing and are flagged, not fabricated.

## Reproducibility

`run-manifest.json` records `recipe_sha256`, `notebook_sha256`, `git_commit`,
Python/cookbook versions, resolved parameters, source SHA-256 and retrieval
time, and the output payload SHA-256. Re-running a recipe against identical
inputs must produce an identical output checksum.

## Promotion gate

`cookbook promote` requires `validation.passed: true` in the run manifest
(`--force` overrides for exceptional cases) and preserves
`license.status: pending_review`. A dataset can only reach `verified` after
human license review, a registered approved source, `verified_at`, and
passing `bangladesh data validate`.
