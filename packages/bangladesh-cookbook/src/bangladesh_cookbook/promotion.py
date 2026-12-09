# Copyright (c) Khulnasoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 Khulnasoft, Ltd.
# SPDX-License-Identifier: MIT

"""Promote a validated staged dataset into the published ``datasets/`` tree."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from bangladesh_data.core.resolver import DatasetId


class PromotionError(RuntimeError):
    """Raised when a staged dataset cannot be promoted."""


def _dataset_relative_path(dataset_id: str) -> Path:
    parsed = DatasetId.parse(dataset_id)
    return Path(parsed.domain) / Path(*parsed.resource.split("."))


def _load_manifest(dataset_dir: Path) -> dict:
    manifest_path = dataset_dir / "run-manifest.json"
    if not manifest_path.is_file():
        raise PromotionError(f"Missing run manifest: {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PromotionError(f"Invalid run manifest: {exc}") from exc
    if not isinstance(manifest, dict):
        raise PromotionError("Run manifest must be a JSON object")
    return manifest


def _load_metadata(dataset_dir: Path) -> dict:
    metadata_path = dataset_dir / "dataset.json"
    if not metadata_path.is_file():
        raise PromotionError(f"Missing dataset metadata: {metadata_path}")
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PromotionError(f"Invalid dataset metadata: {exc}") from exc
    if not isinstance(metadata, dict) or not isinstance(metadata.get("id"), str):
        raise PromotionError("dataset.json must contain a string id")
    return metadata


def promote_dataset(
    dataset_dir: str | Path,
    datasets_root: str | Path = "datasets",
    *,
    replace: bool = False,
    require_passed: bool = True,
) -> Path:
    """Copy a staged cookbook dataset into ``datasets/``.

    Promotion is refused when the run manifest reports validation errors
    (unless ``require_passed=False``) or when the destination already exists
    (unless ``replace=True``). The dataset keeps its ``pending_review``
    license status; human license review is still required before the dataset
    can be marked ``verified``.
    """
    source = Path(dataset_dir).resolve()
    if not source.is_dir():
        raise PromotionError(f"Staged dataset directory not found: {source}")
    manifest = _load_manifest(source)
    if require_passed and manifest.get("validation", {}).get("passed") is not True:
        raise PromotionError(
            "Run manifest reports validation errors; refusing to promote"
        )
    metadata = _load_metadata(source)
    dataset_id = str(metadata["id"])

    root = Path(datasets_root).resolve()
    target = root / _dataset_relative_path(dataset_id)
    if target.exists():
        if not replace:
            raise PromotionError(
                f"Dataset destination already exists: {target} "
                "(pass replace=True to overwrite)"
            )
        shutil.rmtree(target)
    target.parent.mkdir(parents=True, exist_ok=True)

    staging = target.parent / f".{target.name}.promote"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    try:
        (staging / "dataset.json").write_text(
            (source / "dataset.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        primary = metadata.get("primary_file")
        files_raw = metadata.get("files")
        files = files_raw if isinstance(files_raw, list) else []
        copied = False
        for entry in files:
            if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
                continue
            rel = entry["path"]
            if "/" in rel or "\\" in rel or rel.startswith("."):
                raise PromotionError(f"Unsafe file path in dataset.json: {rel!r}")
            payload = source / rel
            if not payload.is_file():
                raise PromotionError(f"Declared file missing: {payload}")
            shutil.copy2(payload, staging / rel)
            copied = True
        if not copied and primary:
            payload = source / str(primary)
            if payload.is_file():
                shutil.copy2(payload, staging / str(primary))
        schema_info = metadata.get("record_schema")
        if isinstance(schema_info, dict) and isinstance(schema_info.get("path"), str):
            rel = schema_info["path"]
            if ".." in Path(rel).parts or rel.startswith("/") or "\\" in rel:
                raise PromotionError(f"Unsafe record schema path: {rel!r}")
            schema_src = source / rel
            if schema_src.is_file():
                schema_dest = staging / rel
                schema_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(schema_src, schema_dest)
        if not any(staging.iterdir()):
            raise PromotionError("Nothing to promote: staged dataset is empty")
        staging.rename(target)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return target
