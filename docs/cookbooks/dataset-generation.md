# Dataset generation

`run_recipe` performs these stages:

1. **Acquire** — resolve `source.access` (`fixture`, `manual`, `download`),
   bound the read, verify `expected_sha256` when set.
2. **Parse** — JSON, CSV, GeoJSON, YAML, or Parquet via
   `bangladesh_catalog.ingestion`.
3. **Transform** — call the recipe's `build_dataset` entrypoint.
4. **Quality** — built-in profile + `quality.py` + record-schema validation.
5. **Stage** — write payload, `dataset.json`, `schemas/`,
   `run-manifest.json`, `quality-report.json` under
   `build/cookbooks/<dataset-id>/`.

## Staged `dataset.json`

Staged metadata follows the existing dataset contract: stable `bd.*` id,
bilingual `name`, `domain`, semver `version`, `status` from
`publication.initial_status`, `license.status: pending_review`, provenance
with source id/name/url/SHA-256/retrieved-at, and a `files` entry with the
payload checksum and record count.

## Promotion

```bash
uv run bangladesh cookbook report bd.geography.divisions   # inspect
uv run bangladesh data validate --root build/cookbooks     # optional check
uv run bangladesh cookbook promote bd.geography.divisions  # publish
uv run bangladesh data validate --root datasets \
  --sources sources/registry.yaml
uv run bangladesh catalog build --source datasets \
  --sources sources/registry.yaml --output build/catalog
```

`promote` maps `bd.<domain>.<resource>` to `datasets/<domain>/<resource>/`,
refuses when the run reported errors, and refuses to overwrite without
`--replace`.
