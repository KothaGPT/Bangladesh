# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Execute cookbook recipes into staged, validated dataset directories."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bangladesh_catalog.downloader import download_source
from bangladesh_catalog.ingestion import parse_source_bytes
from bangladesh_catalog.sources import SourceRegistry

from .profiles import PROFILES, record_schema_issues
from .recipe import Recipe, RecipeError, find_repo_root, resolve_parameters

__all__ = ["RunResult", "CookbookRunError", "run_recipe", "stage_records"]

DEFAULT_MAX_SOURCE_BYTES = 536_870_912


class CookbookRunError(RuntimeError):
    """Raised when a cookbook run cannot complete."""


@dataclass(slots=True)
class RunResult:
    run_id: str
    recipe_id: str
    dataset_id: str
    dataset_dir: Path
    records_path: Path
    manifest_path: Path
    report_path: Path
    records: int
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.errors


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_commit(repo_root: Path) -> str | None:
    override = os.environ.get("BANGLADESH_GIT_COMMIT")
    if override:
        return override
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise CookbookRunError(f"Cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _registry_lookup(repo_root: Path, source_id: str) -> dict[str, Any]:
    registry_path = repo_root / "sources" / "registry.yaml"
    if not registry_path.is_file():
        return {}
    try:
        registry = SourceRegistry.from_file(registry_path)
        source = registry.get(source_id)
    except (KeyError, ValueError, RuntimeError, OSError):
        return {}
    return {
        "name": source.name,
        "url": source.url,
        "license_status": source.license_status,
    }


def _acquire_source(
    recipe: Recipe,
    *,
    repo_root: Path,
    source_path: str | Path | None,
    offline: bool,
) -> tuple[Path, bytes, dict[str, Any]]:
    """Return (path, raw bytes, provenance entry) for the recipe source."""
    source = recipe.document.get("source") or {}
    access = source.get("access")
    max_bytes = source.get("max_bytes") or DEFAULT_MAX_SOURCE_BYTES
    fmt = source.get("format")
    info: dict[str, Any] = {"id": source.get("id"), "access": access}
    retrieved_at = _utcnow()

    if access == "fixture":
        fixture = source.get("fixture")
        if not isinstance(fixture, str):
            raise CookbookRunError("source.fixture must be a string")
        path = recipe.file(fixture)
        if not path.is_file():
            raise CookbookRunError(f"Fixture not found: {path}")
        info["path"] = fixture
    elif access == "manual":
        if source_path is None:
            raise CookbookRunError(
                "Recipe source access is 'manual'; pass --source PATH"
            )
        path = Path(source_path).expanduser().resolve()
        if not path.is_file():
            raise CookbookRunError(f"Source file not found: {path}")
        info["path"] = str(path)
    elif access == "download":
        url = source.get("url")
        if not isinstance(url, str):
            raise CookbookRunError("source.url must be a string for downloads")
        if offline:
            raise CookbookRunError(
                "Recipe requires network access but --offline was given"
            )
        execution = recipe.document.get("execution") or {}
        if execution.get("network_access") is False:
            raise CookbookRunError("Recipe forbids network access")
        from urllib.parse import urlsplit

        host = (urlsplit(url).hostname or "").lower()
        allowed = {host} if host else set()
        registry = _registry_lookup(repo_root, str(source.get("id")))
        registry_url = registry.get("url")
        if isinstance(registry_url, str):
            reg_host = (urlsplit(registry_url).hostname or "").lower()
            if reg_host:
                allowed.add(reg_host)
        if not allowed:
            raise CookbookRunError("Cannot determine download allowlist host")
        cache_dir = repo_root / ".cache" / "cookbooks" / recipe.id
        cache_dir.mkdir(parents=True, exist_ok=True)
        filename = Path(urlsplit(url).path).name or "source.bin"
        path = download_source(
            url,
            cache_dir / filename,
            allowed_hosts=allowed,
            max_bytes=max_bytes,
            expected_sha256=source.get("expected_sha256"),
        )
        info["url"] = url
    else:
        raise CookbookRunError(f"Unsupported source access mode: {access!r}")

    with path.open("rb") as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise CookbookRunError(f"Source exceeds size limit: {path}")
    digest = _sha256_bytes(raw)
    expected = source.get("expected_sha256")
    if expected and expected != digest:
        raise CookbookRunError(
            f"Source SHA-256 mismatch: expected {expected}, got {digest}"
        )

    registry = _registry_lookup(repo_root, str(source.get("id")))
    entry: dict[str, Any] = {
        "id": source.get("id"),
        "name": registry.get("name") or str(source.get("id")),
        "url": info.get("url") or registry.get("url"),
        "access": access,
        "sha256": digest,
        "retrieved_at": retrieved_at,
    }
    if info.get("path"):
        entry["path"] = info["path"]
    return path, raw, entry


def _parse_records(raw: bytes, path: Path, fmt: str | None) -> Any:
    source_format = fmt or path.suffix.removeprefix(".") or "json"
    return parse_source_bytes(raw, path, source_format)


def _count_records(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, list):
        return len(value)
    if isinstance(value, dict) and value.get("type") == "FeatureCollection":
        features = value.get("features")
        return len(features) if isinstance(features, list) else 0
    return 1


def _write_payload(records: list[dict[str, Any]], path: Path, fmt: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "json":
        payload = (
            json.dumps(records, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        ).encode("utf-8")
        path.write_bytes(payload)
    elif fmt == "csv":
        if not records:
            path.write_text("", encoding="utf-8")
            return
        fields: list[str] = []
        for record in records:
            for key in record:
                if key not in fields:
                    fields.append(key)
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    key: (
                        json.dumps(value, ensure_ascii=False)
                        if isinstance(value, (dict, list))
                        else value
                    )
                    for key, value in record.items()
                }
            )
        path.write_text(buffer.getvalue(), encoding="utf-8")
    else:
        raise CookbookRunError(f"Output format {fmt!r} is not supported yet")


def run_recipe(
    recipe: Recipe,
    *,
    repo_root: str | Path | None = None,
    datasets_root: str | Path | None = None,
    parameters: dict[str, Any] | None = None,
    source_path: str | Path | None = None,
    offline: bool = False,
) -> RunResult:
    """Run a recipe end to end and stage the generated dataset.

    The staged directory always receives ``records`` payload, ``dataset.json``
    metadata, ``run-manifest.json``, and ``quality-report.json``. Promotion
    into ``datasets/`` is a separate, explicit step.
    """
    root = Path(repo_root).resolve() if repo_root else find_repo_root(recipe.directory)
    if root is None:
        root = Path.cwd().resolve()
    resolved_params = resolve_parameters(recipe, parameters)

    errors: list[str] = []
    warnings: list[str] = []

    # --- acquire + parse -------------------------------------------------
    source_path_out, raw, source_entry = _acquire_source(
        recipe, repo_root=root, source_path=source_path, offline=offline
    )
    source_doc = recipe.document.get("source") or {}
    parsed = _parse_records(raw, source_path_out, source_doc.get("format"))
    if isinstance(parsed, dict) and parsed.get("type") == "FeatureCollection":
        source_records = parsed.get("features") or []
    elif isinstance(parsed, list):
        source_records = parsed
    elif parsed is None:
        source_records = []
    else:
        source_records = [parsed]
    if not all(isinstance(row, dict) for row in source_records):
        raise CookbookRunError("Source records must be JSON objects")

    # --- transform --------------------------------------------------------
    transform = recipe.document.get("transform") or {}
    module_name = str(transform.get("module"))
    entrypoint_name = str(transform.get("entrypoint"))
    module = _load_module(
        recipe.file(module_name), f"cookbook_{recipe.id.replace('.', '_')}_transform"
    )
    entrypoint = getattr(module, entrypoint_name, None)
    if not callable(entrypoint):
        raise CookbookRunError(
            f"Transform entrypoint {entrypoint_name!r} not callable in {module_name}"
        )
    execution = recipe.document.get("execution") or {}
    try:
        transformed = entrypoint(list(source_records), dict(resolved_params))
    except Exception as exc:  # noqa: BLE001 - recipe code boundary
        if execution.get("allow_errors"):
            errors.append(f"transform failed: {exc}")
            transformed = {"records": []}
        else:
            raise CookbookRunError(f"Transform failed: {exc}") from exc
    if isinstance(transformed, dict):
        records = transformed.get("records")
    else:
        records = transformed
    if not isinstance(records, list) or not all(
        isinstance(row, dict) for row in records
    ):
        raise CookbookRunError("Transform must return a list of record objects")

    # --- quality ----------------------------------------------------------
    dataset_root = Path(datasets_root).resolve() if datasets_root else root / "datasets"
    context: dict[str, Any] = {
        "dataset_root": str(dataset_root),
        "recipe_id": recipe.id,
        "dataset_id": recipe.dataset_id,
    }
    validation_doc = recipe.document.get("validation") or {}
    extra_context = validation_doc.get("context")
    if isinstance(extra_context, dict):
        context.update(extra_context)
    profile_name = validation_doc.get("quality_profile")
    if profile_name:
        profile = PROFILES.get(str(profile_name))
        if profile is None:
            errors.append(f"Unknown quality profile: {profile_name!r}")
        else:
            for issue in profile(list(records), resolved_params, context):
                (errors if issue["level"] == "error" else warnings).append(
                    issue["message"]
                )
    quality_path = recipe.directory / "quality.py"
    if quality_path.is_file():
        quality_module = _load_module(
            quality_path, f"cookbook_{recipe.id.replace('.', '_')}_quality"
        )
        quality_fn = getattr(quality_module, "run_quality", None)
        if callable(quality_fn):
            report = quality_fn(list(records), dict(resolved_params), context) or {}
            for item in report.get("errors", []) or []:
                errors.append(str(item))
            for item in report.get("warnings", []) or []:
                warnings.append(str(item))

    record_schema = None
    schema_rel = validation_doc.get("record_schema")
    staged_schema_rel: str | None = None
    if schema_rel:
        schema_path = recipe.file(str(schema_rel))
        if not schema_path.is_file():
            errors.append(f"Record schema not found: {schema_rel}")
        else:
            try:
                record_schema = json.loads(schema_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"Invalid record schema {schema_rel}: {exc}")
            else:
                for issue in record_schema_issues(list(records), record_schema):
                    errors.append(issue["message"])
                staged_schema_rel = "schemas/record.schema.json"

    # --- stage output -----------------------------------------------------
    output_doc = recipe.document.get("output") or {}
    out_dir_rel = str(output_doc.get("directory") or "")
    if (
        not out_dir_rel.startswith("build/cookbooks/")
        or ".." in Path(out_dir_rel).parts
    ):
        raise CookbookRunError(
            f"output.directory must stay under build/cookbooks/: {out_dir_rel!r}"
        )
    fmt = str(output_doc.get("format") or "json")
    filename = str(output_doc.get("filename") or "records.json")
    dataset_dir = root / out_dir_rel
    dataset_dir.mkdir(parents=True, exist_ok=True)

    staging = Path(tempfile.mkdtemp(prefix=".stage-", dir=dataset_dir))
    try:
        records_path = staging / filename
        _write_payload(list(records), records_path, fmt)
        payload_raw = records_path.read_bytes()
        payload_sha = _sha256_bytes(payload_raw)

        dataset_doc = recipe.document.get("dataset") or {}
        publication = recipe.document.get("publication") or {}
        status = publication.get("initial_status") or "development"
        name_doc = dataset_doc.get("name") or {"en": recipe.dataset_id}
        metadata: dict[str, Any] = {
            "id": recipe.dataset_id,
            "name": {
                "en": name_doc.get("en", recipe.dataset_id),
                **({"bn": name_doc["bn"]} if name_doc.get("bn") else {}),
            },
            "domain": recipe.domain,
            "version": dataset_doc.get("output_version") or "1.0.0",
            "status": status,
            "license": {"status": "pending_review"},
            "provenance": {
                "sources": [source_entry],
                "retrieved_at": source_entry["retrieved_at"],
                "verification_notes": (
                    "Generated by cookbook recipe "
                    f"{recipe.id} v{recipe.version}; source authority and "
                    "redistribution rights have not been reviewed."
                ),
            },
            "primary_file": filename,
            "files": [
                {
                    "path": filename,
                    "format": fmt,
                    "sha256": payload_sha,
                    "records": len(records),
                    "canonical": True,
                }
            ],
        }
        if staged_schema_rel:
            metadata["record_schema"] = {
                "path": staged_schema_rel,
                "version": recipe.version,
            }
        (staging / "dataset.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        if staged_schema_rel and record_schema is not None:
            schema_dest = staging / staged_schema_rel
            schema_dest.parent.mkdir(parents=True, exist_ok=True)
            schema_dest.write_text(
                json.dumps(record_schema, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

        run_id = _run_id(recipe)
        recipe_sha = _sha256_file(recipe.directory / "recipe.yaml")
        notebook_path = recipe.notebook
        notebook_sha = _sha256_file(notebook_path) if notebook_path.is_file() else None
        passed = not errors
        manifest = {
            "run_id": run_id,
            "dataset_id": recipe.dataset_id,
            "recipe_id": recipe.id,
            "recipe_version": recipe.version,
            "recipe_sha256": recipe_sha,
            "notebook_sha256": notebook_sha,
            "git_commit": _git_commit(root),
            "environment": {
                "python": platform.python_version(),
                "cookbook_version": _cookbook_version(),
            },
            "parameters": resolved_params,
            "sources": [source_entry],
            "output": {
                "records": len(records),
                "format": fmt,
                "path": filename,
                "sha256": payload_sha,
            },
            "validation": {
                "passed": passed,
                "errors": len(errors),
                "warnings": len(warnings),
            },
        }
        (staging / "run-manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        report = {
            "run_id": run_id,
            "dataset_id": recipe.dataset_id,
            "recipe_id": recipe.id,
            "quality_profile": profile_name,
            "passed": passed,
            "errors": errors,
            "warnings": warnings,
        }
        (staging / "quality-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        # Atomic-ish swap: remove previous staging contents, move new in.
        for child in dataset_dir.iterdir():
            if child.name.startswith(".stage-") or child == staging:
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        for child in staging.iterdir():
            os.replace(child, dataset_dir / child.name)
        staging.rmdir()
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    final_records = dataset_dir / filename
    return RunResult(
        run_id=run_id,
        recipe_id=recipe.id,
        dataset_id=recipe.dataset_id,
        dataset_dir=dataset_dir,
        records_path=final_records,
        manifest_path=dataset_dir / "run-manifest.json",
        report_path=dataset_dir / "quality-report.json",
        records=len(records),
        errors=errors,
        warnings=warnings,
    )


def _run_id(recipe: Recipe) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    slug = recipe.dataset_id.rsplit(".", 1)[-1]
    return f"{slug}-{stamp}"


def _cookbook_version() -> str:
    try:
        from importlib.metadata import version

        return version("bangladesh-cookbook")
    except Exception:  # noqa: BLE001
        return "0.0.0+local"


def stage_records(
    records: list[dict[str, Any]], path: str | Path, fmt: str = "json"
) -> Path:
    """Write a record list to disk in a supported format."""
    target = Path(path)
    _write_payload(records, target, fmt)
    return target
