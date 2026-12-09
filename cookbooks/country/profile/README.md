# Bangladesh country profile

Cookbook recipe `bd.country.profile` generates `datasets/country/profile/`.

## Run

```bash
uv run bangladesh cookbook run bd.country.profile
uv run bangladesh cookbook report bd.country.profile
```

The fixture under `fixtures/` is a normalized extract of the published
`datasets/country/profile/records.json` used for offline, deterministic
tests. Replace `source.access` with `download` or `manual` and an approved
source before publishing real data.
