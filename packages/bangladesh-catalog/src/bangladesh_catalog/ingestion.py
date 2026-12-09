# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Bounded parsers for local dataset source files."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

DEFAULT_MAX_SOURCE_BYTES = 536_870_912


def _validate_limit(max_bytes: int) -> None:
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")


def parse_source_bytes(
    raw: bytes, source: str | Path, format: str | None = None
) -> Any:
    """Parse already-bounded source bytes without reopening the input file."""
    if not isinstance(raw, bytes):
        raise TypeError("raw must be bytes")
    source_path = Path(source)
    fmt = (format or source_path.suffix.removeprefix(".")).lower()
    try:
        if fmt in {"json", "geojson"}:
            value = json.loads(raw.decode("utf-8-sig"))
            if fmt == "geojson":
                if (
                    not isinstance(value, dict)
                    or value.get("type") != "FeatureCollection"
                ):
                    raise ValueError("GeoJSON input must be a FeatureCollection")
                if not isinstance(value.get("features"), list):
                    raise ValueError(
                        "GeoJSON FeatureCollection features must be an array"
                    )
            return value

        if fmt == "csv":
            stream = io.StringIO(raw.decode("utf-8-sig"), newline="")
            reader = csv.DictReader(stream)
            if reader.fieldnames is None:
                return []
            if len(reader.fieldnames) != len(set(reader.fieldnames)):
                raise ValueError("CSV input contains duplicate column names")
            if any(name is None or not name.strip() for name in reader.fieldnames):
                raise ValueError("CSV input contains an empty column name")
            return list(reader)

        if fmt in {"yaml", "yml"}:
            try:
                import yaml
            except ImportError as exc:
                raise RuntimeError(
                    "Install bangladesh-catalog with its required PyYAML dependency to parse YAML sources"
                ) from exc
            try:
                return yaml.safe_load(raw.decode("utf-8-sig"))
            except yaml.YAMLError as exc:
                raise ValueError(f"Invalid YAML in {source_path}: {exc}") from exc

        if fmt == "parquet":
            try:
                import pyarrow.parquet as pq
            except ImportError as exc:
                raise RuntimeError(
                    "Install bangladesh-catalog[parquet] to parse Parquet"
                ) from exc
            try:
                return pq.read_table(io.BytesIO(raw)).to_pylist()
            except Exception as exc:
                raise ValueError(f"Invalid Parquet file {source_path}: {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError, csv.Error) as exc:
        raise ValueError(f"Could not parse {source_path} as {fmt}: {exc}") from exc
    raise ValueError(f"Unsupported source format: {fmt}")


def parse_source(
    path: str | Path,
    format: str | None = None,
    *,
    max_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
) -> Any:
    """Parse a source file with a hard read limit (including concurrent growth)."""
    _validate_limit(max_bytes)
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    with source.open("rb") as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"Source file exceeds configured limit of {max_bytes} bytes")
    return parse_source_bytes(raw, source, format)
