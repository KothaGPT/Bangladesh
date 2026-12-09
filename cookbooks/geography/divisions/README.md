# Bangladesh Administrative Divisions

Cookbook recipe `bd.geography.divisions` generates `datasets/geography/divisions/`.

## Run

```bash
uv run bangladesh cookbook run bd.geography.divisions
uv run bangladesh cookbook report bd.geography.divisions
```

The fixture under `fixtures/` is a normalized extract of the published
`datasets/geography/divisions/records.json` used for offline, deterministic
tests. Replace `source.access` with `download` or `manual` and an approved
source before publishing real data.
