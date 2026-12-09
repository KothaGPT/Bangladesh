# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Manifest-backed dataset registry with path traversal protection."""

from __future__ import annotations
import json
from copy import deepcopy
from importlib.resources import files
from pathlib import Path, PurePosixPath
from typing import Any
from ..exceptions import (
    DatasetIntegrityError,
    DatasetNotFoundError,
    DatasetTooLargeError,
    InvalidDatasetError,
)
from ..models.dataset import DatasetInfo
from .resolver import DatasetId
from .integrity import sha256_bytes


class DatasetRegistry:
    """Read dataset manifests and payloads from disk or package resources."""

    def __init__(
        self,
        data_dir: Path | None = None,
        *,
        manifest_path: Path | None = None,
        verify_checksums: bool = True,
        max_file_bytes: int | None = 536_870_912,
        max_manifest_bytes: int = 16_777_216,
    ) -> None:
        if not isinstance(verify_checksums, bool):
            raise ValueError("verify_checksums must be a boolean")
        if max_file_bytes is not None and (
            isinstance(max_file_bytes, bool)
            or not isinstance(max_file_bytes, int)
            or max_file_bytes < 1
        ):
            raise ValueError("max_file_bytes must be a positive integer or None")
        if (
            isinstance(max_manifest_bytes, bool)
            or not isinstance(max_manifest_bytes, int)
            or max_manifest_bytes < 1
        ):
            raise ValueError("max_manifest_bytes must be a positive integer")
        self.data_dir = (
            Path(data_dir).expanduser().resolve() if data_dir is not None else None
        )
        self.manifest_path = (
            Path(manifest_path).expanduser().resolve()
            if manifest_path is not None
            else None
        )
        self.verify_checksums = verify_checksums
        self.max_file_bytes = max_file_bytes
        self.max_manifest_bytes = max_manifest_bytes
        self._manifest = self._read_manifest()
        self._entries = self._index(self._manifest)

    def _read_bounded_path(self, path: Path, limit: int, label: str) -> bytes:
        try:
            with path.open("rb") as stream:
                raw = stream.read(limit + 1)
        except OSError as exc:
            raise InvalidDatasetError(f"Cannot read {label} {path}: {exc}") from exc
        if len(raw) > limit:
            raise DatasetTooLargeError(
                f"{label} exceeds configured limit of {limit} bytes: {path}"
            )
        return raw

    def _read_manifest(self) -> dict[str, Any]:
        if self.manifest_path is not None:
            candidate = self.manifest_path
        elif self.data_dir is not None:
            candidate = self.data_dir / "manifest.json"
        else:
            resource = files("bangladesh_data").joinpath("resources/manifest.json")
            try:
                with resource.open("rb") as stream:
                    raw = stream.read(self.max_manifest_bytes + 1)
            except OSError as exc:
                raise InvalidDatasetError(
                    f"Cannot read bundled dataset manifest: {exc}"
                ) from exc
            if len(raw) > self.max_manifest_bytes:
                raise DatasetTooLargeError(
                    f"Bundled dataset manifest exceeds {self.max_manifest_bytes} bytes"
                )
            try:
                value = json.loads(raw.decode("utf-8-sig"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise InvalidDatasetError(
                    f"Cannot parse bundled dataset manifest: {exc}"
                ) from exc
            candidate = None
        if candidate is not None:
            if not candidate.is_file():
                raise InvalidDatasetError(
                    f"Dataset manifest file does not exist: {candidate}"
                )
            raw = self._read_bounded_path(
                candidate, self.max_manifest_bytes, "Dataset manifest"
            )
            try:
                value = json.loads(raw.decode("utf-8-sig"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise InvalidDatasetError(
                    f"Cannot parse dataset manifest {candidate}: {exc}"
                ) from exc
        if not isinstance(value, dict) or not isinstance(
            value.get("datasets", []), list
        ):
            raise InvalidDatasetError(
                "manifest.json must be an object containing a datasets array"
            )
        return value

    @staticmethod
    def _index(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
        entries: dict[str, dict[str, Any]] = {}
        for entry in manifest.get("datasets", []):
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("id"), str)
                or not entry["id"].strip()
            ):
                raise InvalidDatasetError(
                    "Each manifest entry must have a non-empty string id"
                )
            try:
                DatasetId.parse(entry["id"])
            except ValueError as exc:
                raise InvalidDatasetError(str(exc)) from exc
            if entry["id"] in entries:
                raise InvalidDatasetError(f"Duplicate dataset ID: {entry['id']}")
            path = entry.get("path")
            if not isinstance(path, str) or not path:
                raise InvalidDatasetError(f"Dataset {entry['id']} has no path")
            p = PurePosixPath(path)
            if p.is_absolute() or ".." in p.parts or chr(92) in path or not p.parts:
                raise InvalidDatasetError(
                    f"Unsafe dataset path for {entry['id']}: {path}"
                )
            inferred_format = p.suffix.removeprefix(".").lower() or "json"
            normalized_entry = dict(entry)
            normalized_entry.setdefault("format", inferred_format)
            try:
                parsed = DatasetInfo.model_validate(normalized_entry)
            except Exception as exc:
                raise InvalidDatasetError(
                    f"Invalid manifest entry {entry.get('id')!r}: {exc}"
                ) from exc
            if parsed.format.lower() not in {
                "json",
                "yaml",
                "csv",
                "geojson",
                "parquet",
            }:
                raise InvalidDatasetError(
                    f"Unsupported dataset format {parsed.format!r}"
                )
            if parsed.status == "verified":
                license_info = entry.get("license")
                provenance = entry.get("provenance")
                sources = (
                    provenance.get("sources") if isinstance(provenance, dict) else None
                )
                has_source_id = isinstance(sources, list) and any(
                    isinstance(source, dict)
                    and isinstance(source.get("id"), str)
                    and source["id"].strip()
                    for source in sources
                )
                if (
                    not isinstance(license_info, dict)
                    or license_info.get("status") != "approved"
                ):
                    raise InvalidDatasetError(
                        f"Verified dataset {entry['id']} requires an approved license in its runtime manifest"
                    )
                if (
                    not isinstance(provenance, dict)
                    or not provenance.get("verified_at")
                    or not has_source_id
                ):
                    raise InvalidDatasetError(
                        f"Verified dataset {entry['id']} requires verified_at and a source ID in its runtime manifest"
                    )
            entries[entry["id"]] = parsed.model_dump(exclude_none=True) | {
                k: v for k, v in entry.items() if k not in DatasetInfo.model_fields
            }
        return entries

    def list(self) -> list[dict[str, Any]]:
        return [deepcopy(self._entries[k]) for k in sorted(self._entries)]

    def contains(self, dataset_id: str) -> bool:
        return dataset_id in self._entries

    def get_metadata(self, dataset_id: str) -> dict[str, Any]:
        try:
            return deepcopy(self._entries[dataset_id])
        except KeyError as exc:
            raise DatasetNotFoundError(dataset_id) from exc

    def _read_bytes(self, relative: str) -> bytes:
        limit = self.max_file_bytes
        if self.data_dir is not None:
            base = self.data_dir.resolve()
            path = (base / Path(*PurePosixPath(relative).parts)).resolve()
            if base not in path.parents and path != base:
                raise InvalidDatasetError(
                    f"Dataset path escapes configured data directory: {relative}"
                )
            if not path.is_file():
                raise DatasetNotFoundError(
                    f"Dataset data file does not exist: {relative}"
                )
            try:
                with path.open("rb") as stream:
                    raw = stream.read() if limit is None else stream.read(limit + 1)
            except OSError as exc:
                raise InvalidDatasetError(
                    f"Cannot read dataset file {relative!r}: {exc}"
                ) from exc
        else:
            resource = files("bangladesh_data").joinpath(
                "resources", *PurePosixPath(relative).parts
            )
            try:
                with resource.open("rb") as stream:
                    raw = stream.read() if limit is None else stream.read(limit + 1)
            except FileNotFoundError as exc:
                raise DatasetNotFoundError(
                    f"Bundled dataset file does not exist: {relative}"
                ) from exc
            except OSError as exc:
                raise InvalidDatasetError(
                    f"Cannot read bundled dataset file {relative!r}: {exc}"
                ) from exc
        if limit is not None and len(raw) > limit:
            raise DatasetTooLargeError(
                f"Dataset file {relative!r} exceeds configured limit of {limit} bytes"
            )
        return raw

    @staticmethod
    def _validate_record_count(
        entry: dict[str, Any], value: Any, dataset_id: str
    ) -> None:
        expected = entry.get("records")
        if expected is None:
            return
        if isinstance(value, list):
            actual = len(value)
        elif isinstance(value, dict) and value.get("type") == "FeatureCollection":
            features = value.get("features")
            actual = len(features) if isinstance(features, list) else -1
        elif value is None:
            actual = 0
        else:
            actual = 1
        if actual != expected:
            raise DatasetIntegrityError(
                f"Record count mismatch for {dataset_id}: expected {expected}, received {actual}"
            )

    def load(self, dataset_id: str) -> Any:
        entry = self.get_metadata(dataset_id)
        raw = self._read_bytes(entry["path"])
        expected = entry.get("sha256")
        if self.verify_checksums and expected and sha256_bytes(raw) != expected:
            raise DatasetIntegrityError(f"SHA-256 mismatch for dataset {dataset_id}")
        fmt = entry.get("format", Path(entry["path"]).suffix.lstrip(".")).lower()
        try:
            if fmt == "json":
                value = json.loads(raw.decode("utf-8-sig"))
                self._validate_record_count(entry, value, dataset_id)
                return value
            if fmt == "yaml":
                try:
                    import yaml
                except ImportError as exc:
                    raise RuntimeError(
                        "Install bangladesh-data[yaml] to load YAML datasets"
                    ) from exc
                try:
                    value = yaml.safe_load(raw.decode("utf-8-sig"))
                    self._validate_record_count(entry, value, dataset_id)
                    return value
                except yaml.YAMLError as exc:
                    raise InvalidDatasetError(
                        f"Invalid YAML payload for {dataset_id}: {exc}"
                    ) from exc
            if fmt == "csv":
                import csv
                import io

                try:
                    reader = csv.reader(
                        io.StringIO(raw.decode("utf-8-sig"), newline="")
                    )
                    try:
                        headers = next(reader)
                    except StopIteration:
                        return []
                    if not headers or any(not header.strip() for header in headers):
                        raise InvalidDatasetError(
                            f"CSV dataset {dataset_id} has empty column names"
                        )
                    if len(headers) != len(set(headers)):
                        raise InvalidDatasetError(
                            f"CSV dataset {dataset_id} has duplicate column names"
                        )
                    rows: list[dict[str, str]] = []
                    for line_number, row in enumerate(reader, start=2):
                        if len(row) != len(headers):
                            raise InvalidDatasetError(
                                f"CSV dataset {dataset_id} has {len(row)} columns at line {line_number}; expected {len(headers)}"
                            )
                        rows.append(dict(zip(headers, row, strict=True)))
                    self._validate_record_count(entry, rows, dataset_id)
                    return rows
                except csv.Error as exc:
                    raise InvalidDatasetError(
                        f"Invalid CSV payload for {dataset_id}: {exc}"
                    ) from exc
            if fmt == "geojson":
                value = json.loads(raw.decode("utf-8-sig"))
                if (
                    not isinstance(value, dict)
                    or value.get("type") != "FeatureCollection"
                ):
                    raise InvalidDatasetError(
                        f"GeoJSON dataset {dataset_id} must be a FeatureCollection"
                    )
                if not isinstance(value.get("features"), list):
                    raise InvalidDatasetError(
                        f"GeoJSON dataset {dataset_id} must contain a features array"
                    )
                self._validate_record_count(entry, value, dataset_id)
                return value
            if fmt == "parquet":
                try:
                    import pyarrow.parquet as pq
                except ImportError as exc:
                    raise RuntimeError(
                        "Install bangladesh-data[parquet] to load Parquet datasets"
                    ) from exc
                import io

                try:
                    value = pq.read_table(io.BytesIO(raw)).to_pylist()
                    self._validate_record_count(entry, value, dataset_id)
                    return value
                except Exception as exc:
                    raise InvalidDatasetError(
                        f"Invalid Parquet payload for {dataset_id}: {exc}"
                    ) from exc
            raise InvalidDatasetError(
                f"Unsupported dataset format {fmt!r} for {dataset_id}"
            )
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            # The concrete parser branches above wrap parser-specific errors.
            raise InvalidDatasetError(
                f"Invalid {fmt} payload for {dataset_id}: {exc}"
            ) from exc
