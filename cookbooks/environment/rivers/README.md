# Rivers of Bangladesh

Cookbook recipe `bd.environment.rivers` generates `datasets/environment/rivers/`.

## Run

```bash
uv run bangladesh cookbook run bd.environment.rivers
uv run bangladesh cookbook report bd.environment.rivers
```

The fixture under `fixtures/` is a normalized extract of the published
`datasets/environment/rivers/records.json` used for offline, deterministic
tests. Replace `source.access` with `download` or `manual` and an approved
source before publishing real data.
