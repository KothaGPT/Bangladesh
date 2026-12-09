# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from __future__ import annotations
import hashlib
import json
from urllib.parse import urlsplit
from pathlib import Path, PurePosixPath
from typing import Any
from jsonschema import Draft202012Validator, SchemaError
from .schema import dataset_schema, validate_document
from .ingestion import parse_source_bytes


MAX_METADATA_BYTES = 4_194_304
MAX_RECORD_SCHEMA_BYTES = 4_194_304


def _read_bounded(path: Path, limit: int) -> bytes:
    """Read at most limit+1 bytes, protecting against file growth after stat."""
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f"file exceeds configured limit of {limit} bytes")
    return raw


def _is_allowed_source_url(value: Any) -> bool:
    if not isinstance(value, str) or any(
        ord(char) < 0x20 or ord(char) == 0x7F for char in value
    ):
        return False
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        return False
    return bool(
        parsed.scheme in {"http", "https"}
        and parsed.hostname
        and not parsed.username
        and not parsed.password
        and not parsed.fragment
        and not any(char.isspace() for char in value)
        and (port is None or 1 <= port <= 65535)
    )


def _reject_external_schema_references(
    schema: Any, metadata_path: Path, location: str = "#"
) -> None:
    """Reject remote JSON Schema references to prevent validator-side network I/O."""
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key in {"$ref", "$dynamicRef", "$recursiveRef"}:
                if not isinstance(value, str) or not value.startswith("#"):
                    raise ValueError(
                        f"{metadata_path}: external JSON Schema references are not allowed ({key}={value!r})"
                    )
            _reject_external_schema_references(
                value, metadata_path, f"{location}/{key}"
            )
    elif isinstance(schema, list):
        for index, value in enumerate(schema):
            _reject_external_schema_references(
                value, metadata_path, f"{location}/{index}"
            )


def validate_dataset_tree(
    root: str | Path,
    *,
    verify_files: bool = True,
    sources_file: str | Path | None = None,
    max_file_bytes: int = 536_870_912,
) -> list[str]:
    if (
        isinstance(max_file_bytes, bool)
        or not isinstance(max_file_bytes, int)
        or max_file_bytes < 1
    ):
        raise ValueError("max_file_bytes must be a positive integer")
    base = Path(root).resolve()
    errors = []
    seen: dict[str, Path] = {}
    source_registry = None
    if sources_file is not None:
        try:
            from .sources import SourceRegistry

            if not Path(sources_file).is_file():
                raise FileNotFoundError(sources_file)
            source_registry = SourceRegistry.from_file(sources_file)
        except (ValueError, OSError, RuntimeError) as exc:
            errors.append(f"Source registry {sources_file}: {exc}")
    if not base.is_dir():
        return [f"Dataset root is not a directory: {base}"]
    for metadata_path in sorted(base.rglob("dataset.json")):
        resolved_metadata = metadata_path.resolve()
        if base not in resolved_metadata.parents or not resolved_metadata.is_file():
            errors.append(
                f"{metadata_path}: metadata file is a symlink or path outside dataset root"
            )
            continue
        try:
            metadata_raw = _read_bounded(resolved_metadata, MAX_METADATA_BYTES)
            metadata = json.loads(metadata_raw.decode("utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"{metadata_path}: invalid JSON: {exc}")
            continue
        schema_errors = validate_document(metadata, dataset_schema())
        errors.extend(
            f"{metadata_path}{path}: {message}" for path, message in schema_errors
        )
        if not isinstance(metadata, dict):
            continue
        license_raw = metadata.get("license")
        license_info: dict[str, Any] = (
            license_raw if isinstance(license_raw, dict) else {}
        )
        provenance_raw = metadata.get("provenance")
        provenance: dict[str, Any] = (
            provenance_raw if isinstance(provenance_raw, dict) else {}
        )
        if license_info.get("status") == "approved" and not (
            license_info.get("spdx_id") or license_info.get("text")
        ):
            errors.append(
                f"{metadata_path}: approved license requires spdx_id or a license text reference"
            )
        dataset_sources = (
            provenance.get("sources", [])
            if isinstance(provenance.get("sources", []), list)
            else []
        )
        for source_index, source in enumerate(dataset_sources):
            if (
                isinstance(source, dict)
                and source.get("url") is not None
                and not _is_allowed_source_url(source.get("url"))
            ):
                errors.append(
                    f"{metadata_path}: provenance source {source_index} must use a valid HTTP(S) URL without credentials or fragments"
                )
        license_url = license_info.get("source_url")
        if license_url is not None and not _is_allowed_source_url(license_url):
            errors.append(
                f"{metadata_path}: license.source_url must use a valid HTTP(S) URL without credentials or fragments"
            )
        if source_registry is not None:
            for source in dataset_sources:
                source_id = source.get("id") if isinstance(source, dict) else None
                if source_id:
                    try:
                        registered = source_registry.get(source_id)
                    except KeyError:
                        errors.append(
                            f"{metadata_path}: unknown source ID {source_id!r}"
                        )
                    else:
                        if (
                            license_info.get("status") == "approved"
                            and registered.license_status != "approved"
                        ):
                            errors.append(
                                f"{metadata_path}: source {source_id!r} is not approved for redistribution"
                            )
        if metadata.get("status") == "verified":
            if license_info.get("status") != "approved":
                errors.append(
                    f"{metadata_path}: verified datasets require an approved redistribution license"
                )
            if not dataset_sources:
                errors.append(
                    f"{metadata_path}: verified datasets require at least one source"
                )
            if not provenance.get("verified_at"):
                errors.append(f"{metadata_path}: verified datasets require verified_at")
            if not any(
                isinstance(source, dict) and source.get("id")
                for source in dataset_sources
            ):
                errors.append(
                    f"{metadata_path}: verified datasets require at least one registered source ID"
                )
            if source_registry is None:
                errors.append(
                    f"{metadata_path}: verified datasets require a source registry for source and license verification"
                )
            if not metadata.get("files"):
                errors.append(
                    f"{metadata_path}: verified datasets require at least one data file"
                )
            if isinstance(metadata.get("files"), list):
                for file_entry in metadata["files"]:
                    if isinstance(file_entry, dict) and not file_entry.get("sha256"):
                        errors.append(
                            f"{metadata_path}: verified dataset file {file_entry.get('path')!r} requires SHA-256"
                        )
        did = metadata.get("id")
        if isinstance(did, str):
            if did in seen:
                errors.append(
                    f"{metadata_path}: duplicate dataset ID {did!r}; first seen at {seen[did]}"
                )
            else:
                seen[did] = metadata_path
        record_schema = None
        schema_info = metadata.get("record_schema")
        if metadata.get("status") == "verified" and not isinstance(schema_info, dict):
            errors.append(f"{metadata_path}: verified datasets require a record_schema")
        if isinstance(schema_info, dict) and isinstance(schema_info.get("path"), str):
            schema_rel = schema_info["path"]
            schema_pure = PurePosixPath(schema_rel)
            if (
                schema_pure.is_absolute()
                or ".." in schema_pure.parts
                or chr(92) in schema_rel
            ):
                errors.append(
                    f"{metadata_path}: unsafe record schema path {schema_rel!r}"
                )
            else:
                schema_path = (
                    metadata_path.parent / Path(*schema_pure.parts)
                ).resolve()
                if (
                    metadata_path.parent.resolve() not in schema_path.parents
                    or not schema_path.is_file()
                ):
                    errors.append(
                        f"{metadata_path}: record schema file missing or outside dataset: {schema_rel}"
                    )
                else:
                    try:
                        schema_raw = _read_bounded(schema_path, MAX_RECORD_SCHEMA_BYTES)
                        record_schema = json.loads(schema_raw.decode("utf-8"))
                        _reject_external_schema_references(record_schema, metadata_path)
                        Draft202012Validator.check_schema(record_schema)
                    except (
                        OSError,
                        json.JSONDecodeError,
                        SchemaError,
                        ValueError,
                    ) as exc:
                        errors.append(f"{metadata_path}: invalid record schema: {exc}")
                        record_schema = None
        if not verify_files:
            continue
        files_seen: set[str] = set()
        for item in (
            metadata.get("files", []) if isinstance(metadata.get("files"), list) else []
        ):
            if not isinstance(item, dict):
                continue
            rel = item.get("path")
            if not isinstance(rel, str):
                continue
            if rel in files_seen:
                errors.append(f"{metadata_path}: duplicate file reference {rel!r}")
                continue
            files_seen.add(rel)
            pure = PurePosixPath(rel)
            if (
                pure.is_absolute()
                or ".." in pure.parts
                or chr(92) in rel
                or not pure.parts
            ):
                errors.append(f"{metadata_path}: unsafe data file path {rel!r}")
                continue
            path = (metadata_path.parent / Path(*pure.parts)).resolve()
            if metadata_path.parent.resolve() not in path.parents:
                errors.append(
                    f"{metadata_path}: data path escapes dataset directory: {rel}"
                )
                continue
            if not path.is_file():
                errors.append(f"{metadata_path}: referenced file missing: {rel}")
                continue
            try:
                raw = _read_bounded(path, max_file_bytes)
            except (OSError, ValueError) as exc:
                errors.append(f"{metadata_path}: cannot read data file {rel}: {exc}")
                continue
            expected = item.get("sha256")
            if expected and hashlib.sha256(raw).hexdigest() != expected:
                errors.append(f"{metadata_path}: SHA-256 mismatch for {rel}")
                continue
            fmt = item.get("format", path.suffix.lstrip(".")).lower()
            try:
                parsed = parse_source_bytes(raw, path, fmt)
            except (ValueError, RuntimeError, OSError) as exc:
                errors.append(f"{metadata_path}: could not parse {rel}: {exc}")
                continue
            if isinstance(parsed, list):
                rows = parsed
                actual_count = len(parsed)
            elif isinstance(parsed, dict) and parsed.get("type") == "FeatureCollection":
                rows = parsed.get("features", [])
                actual_count = len(rows)
            elif parsed is None:
                rows = []
                actual_count = 0
            else:
                rows = [parsed]
                actual_count = 1
            record_ids: dict[str, int] = {}
            for row_index, row in enumerate(rows):
                if isinstance(row, dict):
                    record_id = row.get("id")
                    if isinstance(record_id, str) and record_id:
                        if record_id in record_ids:
                            errors.append(
                                f"{metadata_path}: duplicate record id {record_id!r} in {rel} "
                                f"at rows {record_ids[record_id]} and {row_index}"
                            )
                        else:
                            record_ids[record_id] = row_index
                if record_schema is not None:
                    try:
                        row_errors = validate_document(row, record_schema)
                    except SchemaError as exc:
                        errors.append(
                            f"{metadata_path}: invalid record schema for {rel}: {exc}"
                        )
                        break
                    for issue_path, issue_message in row_errors[:20]:
                        errors.append(
                            f"{metadata_path}: {rel}[{row_index}]{issue_path}: {issue_message}"
                        )
            expected_records = item.get("records")
            if expected_records is not None and actual_count != expected_records:
                errors.append(
                    f"{metadata_path}: record count mismatch for {rel}: declared {expected_records}, found {actual_count}"
                )
    return errors
