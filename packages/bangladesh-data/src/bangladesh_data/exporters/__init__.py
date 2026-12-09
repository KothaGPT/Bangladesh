# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Export datasets to portable formats."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .csv import export_csv
from .geojson import export_geojson
from .json import export_json
from .parquet import export_parquet
from .yaml import export_yaml


def export_dataset(
    records: Any, destination: str | Path, format: str | None = None
) -> Path:
    """Export dataset records based on an explicit format or destination suffix."""
    selected = (format or Path(destination).suffix.removeprefix(".") or "json").lower()
    if selected == "json":
        return export_json(records, destination)
    if selected == "csv":
        return export_csv(records, destination)
    if selected in {"yaml", "yml"}:
        return export_yaml(records, destination)
    if selected == "parquet":
        return export_parquet(records, destination)
    if selected == "geojson":
        if not isinstance(records, list):
            raise TypeError("GeoJSON export requires a list of Feature objects")
        return export_geojson(records, destination)
    raise ValueError(f"Unsupported export format: {selected}")


__all__ = [
    "export_dataset",
    "export_json",
    "export_csv",
    "export_yaml",
    "export_parquet",
    "export_geojson",
]
