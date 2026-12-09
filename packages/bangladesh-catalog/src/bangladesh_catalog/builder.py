# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from __future__ import annotations
import hashlib
import json
import os
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, cast
from .validation import MAX_METADATA_BYTES, validate_dataset_tree

_FORMAT_PREFERENCE = ("json", "geojson", "csv", "parquet", "yaml")


def _atomic_json(destination: Path, value: dict[str, Any]) -> None:
    fd, tmp = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, destination)
    except Exception:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def _select_primary_file(
    metadata: dict[str, Any], metadata_path: Path
) -> dict[str, Any] | None:
    files = metadata.get("files", [])
    if not files:
        return None
    explicit = metadata.get("primary_file")
    if explicit:
        matches = [item for item in files if item.get("path") == explicit]
        if len(matches) != 1:
            raise ValueError(
                f"{metadata_path}: primary_file {explicit!r} must match exactly one file entry"
            )
        return cast(dict[str, Any], matches[0])
    canonical = [item for item in files if item.get("canonical") is True]
    if len(canonical) == 1:
        return cast(dict[str, Any], canonical[0])
    if len(canonical) > 1:
        raise ValueError(f"{metadata_path}: exactly one file may be marked canonical")
    supported = [item for item in files if item.get("format") in _FORMAT_PREFERENCE]
    for fmt in _FORMAT_PREFERENCE:
        matches = [item for item in supported if item.get("format") == fmt]
        if len(matches) == 1:
            return cast(dict[str, Any], matches[0])
        if len(matches) > 1:
            raise ValueError(
                f"{metadata_path}: multiple {fmt} files; set primary_file or canonical=true"
            )
    return None


def build_catalog(
    source: str | Path,
    output: str | Path,
    *,
    strict: bool = True,
    sources_file: str | Path | None = None,
    max_file_bytes: int = 536_870_912,
) -> dict[str, Any]:
    """Build catalog and loader manifest atomically from reviewed dataset folders.

    Dataset payload paths in `manifest.json` are relative to `source`. Load them
    with `BangladeshData(data_dir=source, manifest_path=output/"manifest.json")`.
    """
    source_path = Path(source).resolve()
    output_path = Path(output)
    errors = validate_dataset_tree(
        source_path, sources_file=sources_file, max_file_bytes=max_file_bytes
    )
    if strict and errors:
        raise ValueError("Dataset validation failed:\n" + "\n".join(errors))
    entries = []
    runtime_entries = []
    if source_path.exists():
        for path in sorted(source_path.rglob("dataset.json")):
            try:
                with path.open("rb") as stream:
                    metadata_raw = stream.read(MAX_METADATA_BYTES + 1)
                if len(metadata_raw) > MAX_METADATA_BYTES:
                    raise ValueError(
                        f"metadata exceeds configured limit of {MAX_METADATA_BYTES} bytes"
                    )
                metadata = json.loads(metadata_raw.decode("utf-8"))
            except (
                OSError,
                UnicodeDecodeError,
                json.JSONDecodeError,
                ValueError,
            ) as exc:
                if strict:
                    raise ValueError(
                        f"Cannot read dataset metadata {path}: {exc}"
                    ) from exc
                errors.append(f"Cannot read dataset metadata {path}: {exc}")
                continue
            if not isinstance(metadata, dict) or not isinstance(
                metadata.get("id"), str
            ):
                if strict:
                    raise ValueError(
                        f"{path}: dataset metadata must be an object with a string id"
                    )
                errors.append(
                    f"{path}: dataset metadata must be an object with a string id"
                )
                continue
            relative_dir = path.parent.relative_to(source_path).as_posix()
            metadata["catalog_path"] = relative_dir
            metadata["metadata_sha256"] = hashlib.sha256(metadata_raw).hexdigest()
            entries.append(metadata)
            try:
                primary = _select_primary_file(metadata, path)
            except (ValueError, AttributeError, TypeError) as exc:
                if strict:
                    raise ValueError(str(exc)) from exc
                errors.append(str(exc))
                continue
            if primary is None:
                continue
            if (
                not isinstance(primary, dict)
                or not isinstance(primary.get("path"), str)
                or not isinstance(primary.get("format"), str)
            ):
                if strict:
                    raise ValueError(f"{path}: primary file entry is malformed")
                errors.append(f"{path}: primary file entry is malformed")
                continue
            runtime_path = PurePosixPath(relative_dir) / PurePosixPath(primary["path"])
            runtime_entry = {
                "id": metadata["id"],
                "path": runtime_path.as_posix(),
                "format": primary["format"],
                "version": metadata["version"],
                "status": metadata["status"],
                "sha256": primary.get("sha256"),
                "records": primary.get("records"),
                "domain": metadata.get("domain"),
                "name": metadata.get("name"),
                "license": metadata.get("license"),
                "provenance": metadata.get("provenance"),
            }
            runtime_entries.append(
                {
                    key: value
                    for key, value in runtime_entry.items()
                    if value is not None
                }
            )
    entries.sort(key=lambda item: item.get("id", ""))
    runtime_entries.sort(key=lambda item: item["id"])
    catalog = {
        "catalog_version": "1.0.0",
        "count": len(entries),
        "datasets": entries,
        "validation_errors": errors if not strict else [],
    }
    runtime_manifest = {"manifest_version": "1.0.0", "datasets": runtime_entries}
    output_path.mkdir(parents=True, exist_ok=True)
    _atomic_json(output_path / "catalog.json", catalog)
    _atomic_json(output_path / "manifest.json", runtime_manifest)
    return catalog
