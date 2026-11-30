# বাংলাদেশ · Bangladesh

**Bangladesh Open Data & Developer Ecosystem** — a Python monorepo for bilingual
Bangladesh reference data, dataset tooling, SDKs, APIs, and CLI tools.

> This repository provides production-oriented software foundations. It does
> **not** claim to contain a complete or authoritative national database.
> Geographic, institutional, demographic, postal, and other external datasets
> are intentionally absent until their provenance, accuracy, license, and
> redistribution rights have been reviewed.

## Packages

| Distribution | Import | Purpose |
|---|---|---|
| `bangladesh-schema` | `bangladesh_schema` | Versioned contracts and validation |
| `bangladesh-data` | `bangladesh_data` | Offline-first dataset registry and models |
| `bangladesh-sdk` | `bangladesh_sdk` | Sync/async API clients and offline adapter |
| `bangladesh-catalog` | `bangladesh_catalog` | Dataset discovery, validation, catalog builds |
| `bangladesh-search` | `bangladesh_search` | Bengali/English metadata and record search |
| `bangladesh-cli` | `bangladesh_cli` | `bangladesh` and `bd` commands |
| `bangladesh-api` | `bangladesh_api` | FastAPI service for installed datasets |

Each package has an independent version and build configuration. The root is a
workspace, not a publishable distribution.

## Requirements and setup

- Python 3.10+
- [uv](https://docs.astral.sh/uv/)

```bash
git clone https://github.com/KothaGPT/bangladesh.git
cd bangladesh
# Replace KothaGPT with the actual GitHub organization or owner.
uv lock
uv sync --all-packages --all-groups
uv run pytest
```

## Quick start

```python
from bangladesh_data import BangladeshData

bd = BangladeshData(language="bn-BD")
print(bd.country().name)  # বাংলাদেশ
print(bd.list_datasets())  # installed dataset metadata
print(bd.get_divisions())  # [] until a divisions dataset is added
```

A local file import is always created as `unverified` with `pending_review`
licensing. It is not automatically safe to redistribute. After reviewing the
source and rights, build the runtime catalog and point the data package at it:

```python
from bangladesh_data import BangladeshData

bd = BangladeshData(data_dir="datasets", manifest_path="build/catalog/manifest.json")
print(bd.list_datasets())
```

Online SDK usage is explicit; no production API URL is invented:

```python
from bangladesh_sdk import Bangladesh

with Bangladesh(base_url="https://your-api.example", offline=False) as bd:
    print(bd.country.get())
```

## Commands

```bash
uv run bangladesh info
uv run bangladesh data list
uv run bangladesh data validate --root datasets
uv run bangladesh data import ./source.csv --id bd.geography.divisions --name-en "Bangladesh divisions" --root datasets
uv run bangladesh catalog build --source datasets --output build/catalog
uv run bangladesh search "ঢাকা"
uv run bangladesh api serve --host 127.0.0.1 --port 8000
```

## Quality checks

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy --config-file .config/mypy.ini packages
uv run pytest --cov
uv run reuse lint
uv build --package bangladesh-data
uv build --package bangladesh-sdk
```

## Dataset governance

A dataset is not publishable until it has a stable ID, schema, record-level
provenance where applicable, source attribution, retrieval date, license and
redistribution decision, quality checks, and a documented update process.
Government-operated does not automatically mean freely redistributable. See
[dataset licensing](docs/data-governance/licensing.md).

## Localization

Default locale: `bn-BD`; supported alternate locale: `en-BD`. Text uses UTF-8
and NFC normalization. Use **Noto Sans Bengali** for rendered Bengali text.
This repository does not bundle font binaries; obtain fonts from an approved,
licensed distribution and preserve its notices.

See [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for completed code paths, external dependencies, and the first-release definition of done. For the publishing steps, see [the release guide](docs/development/releasing.md).

## License

Software is MIT licensed. Dataset and third-party material licensing is
independent and must be evaluated per source.
