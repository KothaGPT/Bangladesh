# Union councils of Bangladesh

Cookbook recipe `bd.geography.unions` generates `datasets/geography/unions/`.

## Run

```bash
uv run bangladesh cookbook run bd.geography.unions
uv run bangladesh cookbook report bd.geography.unions
```

The fixture under `fixtures/` is a normalized extract of the published
`datasets/geography/unions/records.json` used for offline, deterministic
tests. Replace `source.access` with `download` or `manual` and an approved
source before publishing real data.
