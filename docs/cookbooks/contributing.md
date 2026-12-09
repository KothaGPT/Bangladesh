# Contributing cookbooks

## Adding a recipe

```bash
uv run bangladesh cookbook init bd.<domain>.<name>
```

This scaffolds `cookbooks/<domain>/<name>/` from `_template`. Then:

1. **Source** — pick an entry from `sources/registry.yaml`. All sources are
   `pending_review`; do not mark data verified or claim redistribution rights.
   Prefer `access: fixture` with a small committed extract for CI, and document
   how to refresh it from the real source.
2. **Fixture** — keep fixtures small enough to review in a diff. Record the
   upstream URL, retrieval date, and SHA-256 in the recipe README or fixture
   header comments.
3. **Transform** — keep `build_dataset` pure: no network, no wall-clock
   dependence, deterministic output for identical input. Use
   `bangladesh_cookbook.normalize` helpers; never fabricate translations.
4. **Quality** — choose the closest built-in `quality_profile` and add
   `validation.context` (e.g. `parent_dataset`, `record_type`). Put
   dataset-specific rules in `quality.py`.
5. **Schema** — add `schemas/record.schema.json` for new record shapes.
6. **Tests** — cover mapping, deduplication, missing-field handling, and the
   `language` parameter in `tests/test_transform.py`.

## Before opening a PR

```bash
uv run bangladesh cookbook validate --all
uv run bangladesh cookbook run --all --offline
uv run pytest packages/bangladesh-cookbook/tests cookbooks tests/cookbook
uv run bangladesh data validate --root build/cookbooks \
  --sources sources/registry.yaml
```

## Promotion checklist

A staged dataset may only be promoted after:

- [ ] Source license reviewed; `sources/registry.yaml` entry approved with an
      SPDX ID, or dataset kept at `pending_review`/`unverified`.
- [ ] `quality-report.json` shows zero errors; warnings acknowledged.
- [ ] `run-manifest.json` parameters and checksums recorded.
- [ ] `bangladesh data validate --root datasets --sources sources/registry.yaml`
      passes after promotion.
- [ ] Catalog rebuilt: `bangladesh catalog build --source datasets ...`.
