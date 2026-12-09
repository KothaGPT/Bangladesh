# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Cross-dataset geographic integrity checks.

These checks compare boundary datasets (GeoJSON ``FeatureCollection``
payloads) against the administrative record datasets published alongside
them. They are intentionally non-blocking: findings are returned as warning
strings so maintainers can review data-quality gaps without failing
``validate_dataset_tree``, which only enforces per-dataset invariants.
"""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath
from typing import Any

from .ingestion import parse_source_bytes
from .validation import MAX_METADATA_BYTES, _read_bounded

# Generous bounding box covering Bangladesh including its maritime margin.
# Coordinates outside this box indicate a likely projection or source error.
BANGLADESH_BBOX = (87.5, 20.0, 93.0, 27.0)

BOUNDARY_TYPE_TO_ADMIN_TYPE = {
    "division_boundary": "division",
    "district_boundary": "district",
    "upazila_boundary": "upazila",
    "union_boundary": "union",
}

POLYGON_GEOMETRY_TYPES = {"Polygon", "MultiPolygon"}

# Administrative level order for parent_id checks. A record of one level must
# reference a record of the preceding level (e.g. upazila -> district).
ADMIN_LEVELS = ("division", "district", "upazila", "union")

# Bound coordinate scanning so very large boundary files stay cheap; the
# remaining features are still checked for structure and identity.
MAX_COORDINATE_SCAN_FEATURES = 200
MAX_EXAMPLES = 5


def _load_json(path: Path, max_file_bytes: int) -> Any:
    raw = _read_bounded(path, max_file_bytes)
    return json.loads(raw.decode("utf-8-sig"))


def _safe_dataset_file(metadata_path: Path, rel: Any) -> Path | None:
    if not isinstance(rel, str):
        return None
    pure = PurePosixPath(rel)
    if pure.is_absolute() or ".." in pure.parts or chr(92) in rel:
        return None
    path = (metadata_path.parent / Path(*pure.parts)).resolve()
    if metadata_path.parent.resolve() not in path.parents or not path.is_file():
        return None
    return path


def _iter_dataset_metadata(base: Path, warnings: list[str]):
    for metadata_path in sorted(base.rglob("dataset.json")):
        resolved = metadata_path.resolve()
        if base not in resolved.parents or not resolved.is_file():
            continue
        try:
            metadata = _load_json(resolved, MAX_METADATA_BYTES)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            warnings.append(f"{metadata_path}: cannot read metadata: {exc}")
            continue
        if isinstance(metadata, dict) and metadata.get("domain") == "geography":
            yield metadata_path, metadata


def _dataset_files(metadata: dict[str, Any]) -> list[dict[str, Any]]:
    files = metadata.get("files")
    if not isinstance(files, list):
        return []
    return [item for item in files if isinstance(item, dict)]


def _load_admin_records(
    base: Path, warnings: list[str], max_file_bytes: int
) -> dict[str, dict[str, dict[str, Any]]]:
    """Load admin records grouped by ``type`` then record ``id``."""
    records: dict[str, dict[str, dict[str, Any]]] = {}
    for metadata_path, metadata in _iter_dataset_metadata(base, warnings):
        dataset_id = metadata.get("id", str(metadata_path))
        for entry in _dataset_files(metadata):
            fmt = str(entry.get("format", "")).lower()
            rel = entry.get("path")
            path = _safe_dataset_file(metadata_path, rel)
            if fmt not in {"json"} or path is None:
                continue
            try:
                payload = _load_json(path, max_file_bytes)
            except (
                OSError,
                UnicodeDecodeError,
                json.JSONDecodeError,
                ValueError,
            ) as exc:
                warnings.append(f"{dataset_id}: cannot read records {rel}: {exc}")
                continue
            if not isinstance(payload, list):
                continue
            for row in payload:
                if not isinstance(row, dict):
                    continue
                record_id = row.get("id")
                record_type = row.get("type")
                if (
                    isinstance(record_id, str)
                    and record_id
                    and isinstance(record_type, str)
                ):
                    records.setdefault(record_type, {})[record_id] = row
    return records


def _admin_record_ids(
    records: dict[str, dict[str, dict[str, Any]]],
) -> dict[str, set[str]]:
    return {record_type: set(rows) for record_type, rows in records.items()}


def _check_admin_hierarchy(
    records: dict[str, dict[str, dict[str, Any]]], warnings: list[str]
) -> None:
    """Check parent_id presence and references across admin levels."""
    for index, record_type in enumerate(ADMIN_LEVELS):
        rows = records.get(record_type, {})
        if not rows:
            continue
        label = f"admin type {record_type!r}"
        if index == 0:
            rooted = sorted(
                rid for rid, row in rows.items() if row.get("parent_id") is not None
            )
            if rooted:
                warnings.append(
                    f"{label}: {len(rooted)} records unexpectedly set parent_id "
                    f"(root level should have none): {sample_ids(rooted)}"
                )
            continue
        parent_type = ADMIN_LEVELS[index - 1]
        parent_ids = set(records.get(parent_type, {}))
        missing: list[str] = []
        unknown: list[str] = []
        for rid, row in sorted(rows.items()):
            parent_id = row.get("parent_id")
            if parent_id is None:
                missing.append(rid)
                continue
            # Record IDs are only unique within a type, so parent_id == rid is
            # valid when a child shares its slug with the parent (e.g. district
            # "dhaka" -> division "dhaka"); only unknown parents are errors.
            if not isinstance(parent_id, str) or not parent_id.strip():
                unknown.append(f"{rid}->{parent_id!r}")
                continue
            if parent_id not in parent_ids:
                unknown.append(f"{rid}->{parent_id}")
        if missing:
            warnings.append(
                f"{label}: {len(missing)} of {len(rows)} records lack parent_id "
                f"(expected {parent_type!r} parent): {sample_ids(missing)}"
            )
        if unknown:
            warnings.append(
                f"{label}: {len(unknown)} records have a missing, self-referential, "
                f"or unknown {parent_type!r} parent_id: {sample_ids(unknown)}"
            )


def sample_ids(items: list[Any]) -> str:
    shown = ", ".join(repr(item) for item in items[:MAX_EXAMPLES])
    rest = len(items) - MAX_EXAMPLES
    return f"{shown}{f' (+{rest} more)' if rest > 0 else ''}"


def _positions_within_bbox(coordinates: Any) -> bool:
    """Return False if any position falls outside BANGLADESH_BBOX."""
    min_lon, min_lat, max_lon, max_lat = BANGLADESH_BBOX
    stack = [coordinates]
    while stack:
        node = stack.pop()
        if isinstance(node, (list, tuple)):
            if len(node) >= 2 and all(isinstance(v, (int, float)) for v in node[:2]):
                lon, lat = node[0], node[1]
                if not (min_lon <= lon <= max_lon and min_lat <= lat <= max_lat):
                    return False
                continue
            stack.extend(node)
    return True


def _check_feature_collection(
    dataset_id: str,
    value: Any,
    admin_ids: dict[str, set[str]],
    warnings: list[str],
) -> None:
    features = value.get("features") if isinstance(value, dict) else None
    if not isinstance(features, list):
        warnings.append(f"{dataset_id}: GeoJSON payload is not a FeatureCollection")
        return

    seen_ids: dict[str, int] = {}
    missing_id = 0
    duplicate_ids: list[str] = []
    bad_geometry: list[int] = []
    out_of_bbox: list[int] = []
    scanned = 0
    # feature id -> admin type for cross-dataset coverage
    boundary_ids: dict[str, str] = {}
    unmapped_types: dict[str, int] = {}

    for index, feature in enumerate(features):
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            bad_geometry.append(index)
            continue
        geometry = feature.get("geometry")
        if (
            not isinstance(geometry, dict)
            or geometry.get("type") not in POLYGON_GEOMETRY_TYPES
            or not geometry.get("coordinates")
        ):
            bad_geometry.append(index)
        elif scanned < MAX_COORDINATE_SCAN_FEATURES:
            scanned += 1
            if not _positions_within_bbox(geometry["coordinates"]):
                out_of_bbox.append(index)

        props = feature.get("properties")
        props = props if isinstance(props, dict) else {}
        feature_id = props.get("id")
        boundary_type = props.get("type")
        admin_type = (
            BOUNDARY_TYPE_TO_ADMIN_TYPE.get(boundary_type)
            if isinstance(boundary_type, str)
            else None
        )
        if admin_type is None and isinstance(boundary_type, str):
            unmapped_types[boundary_type] = unmapped_types.get(boundary_type, 0) + 1
        if not isinstance(feature_id, str) or not feature_id.strip():
            missing_id += 1
            continue
        if feature_id in seen_ids:
            if feature_id not in duplicate_ids:
                duplicate_ids.append(feature_id)
        else:
            seen_ids[feature_id] = index
        if admin_type is not None and feature_id not in boundary_ids:
            boundary_ids[feature_id] = admin_type

    if missing_id:
        warnings.append(
            f"{dataset_id}: {missing_id} of {len(features)} features lack a stable "
            "properties.id; they cannot be cross-checked against admin records"
        )
    if duplicate_ids:
        warnings.append(
            f"{dataset_id}: duplicate feature ids: {sample_ids(duplicate_ids)}"
        )
    if bad_geometry:
        warnings.append(
            f"{dataset_id}: {len(bad_geometry)} features are not Features with "
            f"Polygon/MultiPolygon geometry; indexes: {sample_ids(bad_geometry)}"
        )
    if out_of_bbox:
        warnings.append(
            f"{dataset_id}: {len(out_of_bbox)} features (first "
            f"{MAX_COORDINATE_SCAN_FEATURES} scanned) have coordinates outside the "
            f"Bangladesh bounding box {BANGLADESH_BBOX}; indexes: {sample_ids(out_of_bbox)}"
        )
    if scanned == MAX_COORDINATE_SCAN_FEATURES and len(features) > scanned:
        warnings.append(
            f"{dataset_id}: coordinate bounds checked for first "
            f"{MAX_COORDINATE_SCAN_FEATURES} of {len(features)} features only"
        )
    for boundary_type, count in sorted(unmapped_types.items()):
        warnings.append(
            f"{dataset_id}: {count} features have boundary type {boundary_type!r} "
            "with no matching administrative dataset for cross-checking"
        )

    # Cross-dataset coverage per admin type.
    by_admin_type: dict[str, list[str]] = {}
    for feature_id, admin_type in boundary_ids.items():
        by_admin_type.setdefault(admin_type, []).append(feature_id)
    for admin_type, ids in sorted(by_admin_type.items()):
        known = admin_ids.get(admin_type, set())
        unmatched = sorted(set(ids) - known)
        missing = sorted(known - set(ids))
        if unmatched:
            warnings.append(
                f"{dataset_id}: {len(unmatched)} boundary ids have no "
                f"{admin_type!r} admin record: {sample_ids(unmatched)}"
            )
        if missing:
            warnings.append(
                f"{dataset_id}: {len(missing)} {admin_type!r} admin records have "
                f"no boundary feature: {sample_ids(missing)}"
            )


def validate_geography_integrity(
    root: str | Path,
    *,
    max_file_bytes: int = 536_870_912,
) -> list[str]:
    """Return non-blocking geographic integrity warnings for a dataset tree.

    Checks ``geography`` domain datasets on two axes: administrative record
    ``parent_id`` integrity across ADMIN_LEVELS, and GeoJSON boundary payloads
    compared against the administrative records (geometry types, coordinate
    bounds, feature identity, and coverage). Structural dataset errors remain
    the responsibility of ``validate_dataset_tree``.
    """
    if (
        isinstance(max_file_bytes, bool)
        or not isinstance(max_file_bytes, int)
        or max_file_bytes < 1
    ):
        raise ValueError("max_file_bytes must be a positive integer")
    base = Path(root).resolve()
    if not base.is_dir():
        return [f"Dataset root is not a directory: {base}"]

    warnings: list[str] = []
    admin_records = _load_admin_records(base, warnings, max_file_bytes)
    admin_ids = _admin_record_ids(admin_records)
    _check_admin_hierarchy(admin_records, warnings)

    for metadata_path, metadata in _iter_dataset_metadata(base, warnings):
        dataset_id = metadata.get("id", str(metadata_path))
        geojson_entries = [
            entry
            for entry in _dataset_files(metadata)
            if str(entry.get("format", "")).lower() in {"geojson"}
            or str(entry.get("path", "")).lower().endswith(".geojson")
        ]
        for entry in geojson_entries:
            path = _safe_dataset_file(metadata_path, entry.get("path"))
            rel = entry.get("path")
            if path is None:
                warnings.append(f"{dataset_id}: unsafe or missing GeoJSON path {rel!r}")
                continue
            try:
                payload = parse_source_bytes(
                    _read_bounded(path, max_file_bytes),
                    path,
                    str(entry.get("format", "geojson")).lower(),
                )
            except (OSError, ValueError, RuntimeError) as exc:
                warnings.append(f"{dataset_id}: cannot parse {rel}: {exc}")
                continue
            _check_feature_collection(dataset_id, payload, admin_ids, warnings)
    return warnings
