# Releasing the two primary PyPI packages

The repository contains separate Trusted Publishing workflows for the two
primary distributions. Configure a PyPI pending publisher for each project.

## PyPI pending publisher settings

For `bangladesh-data`:

- Owner: the exact GitHub user or organization that owns the repository
- Repository: `bangladesh`
- Workflow: `publish-data.yml`
- Environment: `pypi`

For `bangladesh-sdk`:

- Owner: the exact GitHub user or organization that owns the repository
- Repository: `bangladesh`
- Workflow: `publish-sdk.yml`
- Environment: `pypi`

The owner and repository fields must match the actual GitHub URL. Do not leave
placeholder organization names in production configuration. Create the `pypi`
GitHub Actions environment and protect release permissions according to the
maintainers' policy.

## Release order

1. Update `packages/bangladesh-data/pyproject.toml` version and its changelog.
2. Run `uv run python -m tools.release.validate --package bangladesh-data --tag bangladesh-data-vX.Y.Z`.
3. Create and publish the GitHub release with tag `bangladesh-data-vX.Y.Z`.
4. Verify the package is installable from PyPI in a clean environment.
5. Update the SDK dependency constraint if needed, then update SDK version and changelog.
6. Run the equivalent validation and publish release `bangladesh-sdk-vX.Y.Z`.

The SDK publication workflow builds `bangladesh-data` to validate its dependency
artifact but publishes only the SDK. `bangladesh-data` must already be available
from PyPI at a version satisfying the SDK's dependency.

## Pre-release checks

```bash
uv lock
uv sync --all-packages --all-groups
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy --config-file .config/mypy.ini packages
uv run reuse lint
uv build --package bangladesh-data
uv build --package bangladesh-sdk
```

Do not publish until the data package's dataset payloads and redistribution
rights have been reviewed. The software MIT license does not grant rights to
external datasets.


## Local release validation status

The workspace tests and source/configuration checks have been run. A committed
lockfile and wheel/sdist artifacts still require dependency-index access to
resolve Hatchling and the complete development dependency set. The repository
has not been published to PyPI by this scaffold-generation process.
