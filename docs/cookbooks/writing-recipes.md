# Writing recipes

A recipe lives at `cookbooks/<domain>/<name>/recipe.yaml` and is validated
against `cookbooks/schemas/recipe.schema.json`.

## Minimal recipe

```yaml
api_version: cookbook/v1
id: bd.geography.divisions
version: 0.1.0
dataset:
  id: bd.geography.divisions
  name: { en: Bangladesh Administrative Divisions, bn: "বাংলাদেশের প্রশাসনিক বিভাগসমূহ" }
  domain: geography
source:
  id: bbs                      # must exist in sources/registry.yaml
  access: fixture              # fixture | manual | download
  format: csv
  fixture: fixtures/divisions.csv
transform:
  module: transform.py
  entrypoint: build_dataset
validation:
  record_schema: schemas/record.schema.json
  quality_profile: administrative_geography
output:
  directory: build/cookbooks/bd.geography.divisions
  format: json
  filename: records.json
execution:
  timeout_seconds: 600
  allow_errors: false
  network_access: false
publication:
  initial_status: development
  require_human_review: true
```

## Source access modes

- `fixture` — reads `source.fixture` relative to the recipe directory.
  Fully offline; use for tests and reproducible CI.
- `manual` — requires `--source PATH` at run time.
- `download` — fetches `source.url` through the allowlisted downloader into
  `.cache/cookbooks/`; blocked by `--offline` and by
  `execution.network_access: false`.

`source.expected_sha256` pins the input bytes when known.

## Parameters

Declare tunables under `parameters:` with a `default` and optional `choices`.
Override from the CLI with repeated `--param key=value` flags or by editing
`PARAMETERS` in `build.ipynb`. Unknown keys and values outside `choices` are
rejected.

## Transform contract

`transform.py` must expose `build_dataset(records, parameters)` returning a
list of record mappings (or a dict with a `records` key). Use
`bangladesh_cookbook.normalize` helpers (`normalize_text`, `slugify`,
`contains_bengali`) — they normalize Unicode NFC and whitespace but never
translate.

## Quality

- `validation.quality_profile` selects a built-in profile
  (`generic`, `administrative_geography`).
- `validation.context` passes extra keys (e.g. `parent_dataset`,
  `record_type`) to the profile.
- `quality.py` may define `run_quality(records, parameters, context)`
  returning `{"errors": [...], "warnings": [...]}`.
- `validation.record_schema` points to a JSON Schema applied to every record.
