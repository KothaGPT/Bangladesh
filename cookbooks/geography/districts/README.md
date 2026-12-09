# Bangladesh Districts

Cookbook recipe `bd.geography.districts` generates `datasets/geography/districts/`.

## Run

```bash
uv run bangladesh cookbook run bd.geography.districts
uv run bangladesh cookbook report bd.geography.districts
```

The fixture under `fixtures/` is a normalized extract of the published
`datasets/geography/districts/records.json` used for offline, deterministic
tests. Replace `source.access` with `download` or `manual` and an approved
source before publishing real data.
