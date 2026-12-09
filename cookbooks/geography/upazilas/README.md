# Bangladesh Upazilas

Cookbook recipe `bd.geography.upazilas` generates `datasets/geography/upazilas/`.

## Run

```bash
uv run bangladesh cookbook run bd.geography.upazilas
uv run bangladesh cookbook report bd.geography.upazilas
```

The fixture under `fixtures/` is a normalized extract of the published
`datasets/geography/upazilas/records.json` used for offline, deterministic
tests. Replace `source.access` with `download` or `manual` and an approved
source before publishing real data.
