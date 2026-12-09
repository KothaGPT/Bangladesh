# Production implementation plan

This plan is the execution checklist for the `bangladesh` monorepo. It distinguishes
software implementation from work that requires verified external data, account
configuration, or an operator-controlled deployment. A code scaffold must never
be described as a complete national database or a live public service.

## Release target

The first public release target is the pair of PyPI distributions already selected
by the maintainers:

1. `bangladesh-data` — offline-first, bilingual dataset runtime.
2. `bangladesh-sdk` — synchronous and asynchronous clients for the data package
   and an explicitly configured Bangladesh API endpoint.

The first release is `0.1.0` (alpha). Additional workspace distributions are
independently buildable but are not prerequisites for installing either of the
two primary packages.

## Status

| Workstream | Status | Acceptance condition |
|---|---|---|
| Monorepo and package boundaries | Implemented | Seven independently described distributions; root is workspace-only |
| `bangladesh-data` runtime | Implemented | Manifest validation, safe paths, checksums, bounded reads, typed models and offline access |
| `bangladesh-sdk` sync/async clients | Implemented | Explicit offline/online mode, HTTPS policy, bounded retry, cache and lifecycle handling |
| Shared schemas | Implemented | Versioned JSON Schema resources and validation helpers |
| Dataset metadata and provenance | Implemented | Source registry, SPDX/license state and verified-data release gates |
| Ingestion and catalog pipeline | Implemented | Bounded parsers, local import, checksums, validation, deterministic runtime manifest |
| CLI | Implemented | Info, data list/show/import/validate, catalog build, search, export, API serve and cookbook recipe lifecycle commands |
| Cookbook / dataset generation | Implemented | Recipe schema, discovery, staged notebook/pipeline execution, quality profiles, run manifests and gated promotion; six pilot recipes cover every published dataset |
| REST API | Implemented | Health, country, datasets, domain resources, geography and search routes |
| Search | Implemented | Bengali-aware Unicode tokenization and deterministic matching |
| Automated tests | Implemented | Package and repository behavior covered by tests |
| CI and release workflows | Implemented | Test, lint, type-check, security, REUSE, build and Trusted Publishing workflow definitions |
| Documentation | Implemented | Architecture, installation, SDK, data governance, localization and release guidance |
| Authoritative Bangladesh data | Blocked on source review | Each dataset has traceable authority, allowed redistribution terms, bilingual validation and review evidence |
| External provider integrations | Blocked on source/API selection | Documented provider contract, terms, stable API and integration tests |
| PyPI publishing | Operator action required | Pending publishers configured in PyPI and GitHub environment/permissions confirmed |
| Production API hosting | Operator action required | Domain, TLS, secrets, monitoring, rate limiting, backups and deployment target configured |
| Public web application | Not in first release | Product requirements, frontend stack, hosting and API contract selected |

## Phase A — Foundation and package contracts

- [x] Adopt a Python `src/` layout and independent package metadata.
- [x] Keep the workspace root non-publishable.
- [x] Separate code licensing from dataset licensing.
- [x] Define stable IDs as `bd.<domain>.<resource>`.
- [x] Define Bengali `bn-BD` and English `en-BD` locale behavior.
- [x] Include typed package markers and typed domain models.
- [x] Generate and review a committed `uv.lock` on a network-enabled maintainer machine.
- [x] Run distribution builds on the supported Python/platform matrix.

## Phase B — `bangladesh-data`

- [x] Load packaged or external JSON manifests.
- [x] Validate dataset IDs, formats, paths, duplicate IDs and metadata.
- [x] Reject traversal and resolved paths outside the configured data root.
- [x] Bound payload reads and verify optional SHA-256 digests.
- [x] Support JSON, CSV, GeoJSON, YAML and optional Parquet.
- [x] Provide country, geography, postal, address and generic domain accessors.
- [x] Provide atomic JSON, CSV, YAML, GeoJSON and optional Parquet exporters.
- [ ] Add real records only after per-dataset source, license and quality review.
- [x] Exercise installed-wheel resource loading after the first package build.

## Phase C — `bangladesh-sdk`

- [x] Provide sync and async client classes.
- [x] Make offline behavior the default and prohibit accidental network access in offline mode.
- [x] Require HTTPS for non-local online endpoints.
- [x] Validate resource paths, API keys, timeouts and retry policy inputs.
- [x] Retry only safe GET operations with bounded delay and supported retry status codes.
- [x] Provide optional bounded in-memory TTL caching.
- [x] Expose country, geography, address, postal, government, education, healthcare, transport, search and generic domain resources.
- [ ] Add provider adapters only after a source/API and its usage terms have been selected.
- [ ] Verify live provider behavior against a controlled staging endpoint.

## Phase D — dataset catalog and governance

- [x] Register source metadata in YAML with validation.
- [x] Parse supported source file formats with bounded local reads.
- [x] Restrict source downloads to explicit HTTPS host allowlists, size limits and optional checksums.
- [x] Import local files into a staged dataset directory with `unverified` and `pending_review` status.
- [x] Validate dataset metadata, record schema, counts, duplicate record IDs, file paths and checksums.
- [x] Require registered source IDs, review timestamp, record schema and approved redistribution status for `verified` datasets.
- [x] Emit reproducible catalog and runtime manifest files.
- [x] Provide a recipe-driven cookbook (`cookbooks/`, `bangladesh-cookbook`, `bangladesh cookbook`) that stages generated datasets with checksums, provenance and quality reports before explicit promotion.
- [ ] Define per-domain source-of-truth and update frequency with maintainers.
- [ ] Complete legal/license review for each imported dataset.
- [ ] Add domain-specific hierarchy and geographic integrity rules alongside each real dataset (administrative geography profile implemented for divisions/districts/upazilas/unions; cross-dataset boundary integrity checks implemented in `bangladesh_catalog.geography.validate_geography_integrity` and reported as non-blocking warnings by `bangladesh data validate`; extend as new domains land).

## Phase E — API, CLI and web platform

- [x] Provide a Typer CLI for local dataset lifecycle operations.
- [x] Provide read-only FastAPI routes with request IDs and optional API-key middleware.
- [x] Provide OpenAPI docs and configurable CORS exact-origin allowlists.
- [ ] Enforce production rate limits at the API gateway/reverse proxy; the optional in-process `RateLimitMiddleware` (`BANGLADESH_RATE_LIMIT` / `rate_limit`) is per-process defense in depth and does not provide distributed rate limiting.
- [ ] Configure production secrets, TLS termination, access logs, metrics, alerting and backups.
- [ ] Implement the web catalog only after its requirements and deployment target are approved.

## Phase F — release and supply-chain

- [x] Define independent semantic versions and release tag validation.
- [x] Validate changelog headings and wheel/sdist artifact naming before publication.
- [x] Define separate GitHub Trusted Publishing workflows for `bangladesh-data` and `bangladesh-sdk`.
- [ ] Configure the PyPI pending publisher for `bangladesh-data` using `publish-data.yml` and environment `pypi`.
- [ ] Configure the PyPI pending publisher for `bangladesh-sdk` using `publish-sdk.yml` and environment `pypi`.
- [ ] Publish `bangladesh-data` before `bangladesh-sdk` because the SDK declares it as a runtime dependency.
- [ ] Confirm project ownership, repository owner/name, workflow filename and environment in the PyPI publisher settings.
- [ ] Generate and inspect SBOMs and attestations in the release environment.
- [ ] Execute a clean installation test from PyPI outside the monorepo.

## Definition of done for the first public release

- [x] `uv lock` succeeds and `uv sync --all-packages --all-groups` installs cleanly.
- [x] All tests, lint, type checks, REUSE checks and security audit pass in CI.
- [x] Wheels and sdists are built for `bangladesh-data` and `bangladesh-sdk`.
- [ ] `bangladesh-data` is published and can be installed in a clean environment.
- [ ] `bangladesh-sdk` is published and can be installed in a clean environment.
- [ ] SDK offline examples run without network access.
- [ ] SDK online examples pass against an explicitly configured staging API.
- [ ] No external dataset is shipped without documented permission, source and verification status.

## Known non-code dependencies

The earlier lack of package-index access has been resolved: `uv lock` and
`uv sync --all-packages --all-groups` now complete cleanly, the committed
`uv.lock` resolves all workspace dependencies, and wheel/sdist builds for all
eight distributions are verified locally and in CI. Remaining work is limited
to release-operator actions (PyPI pending publishers) and dataset licensing
review, not build infrastructure.
