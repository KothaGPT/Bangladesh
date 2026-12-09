# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""GeoJSON FeatureCollection exporter."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .json import export_json


def export_geojson(
    features: Sequence[Mapping[str, Any]], destination: str | Path
) -> Path:
    for index, feature in enumerate(features):
        if feature.get("type") != "Feature":
            raise ValueError(f"Item {index} is not a GeoJSON Feature")
        if "geometry" not in feature or "properties" not in feature:
            raise ValueError(f"Feature {index} must contain geometry and properties")
        geometry = feature["geometry"]
        if geometry is not None and (
            not isinstance(geometry, Mapping)
            or geometry.get("type")
            not in {
                "Point",
                "MultiPoint",
                "LineString",
                "MultiLineString",
                "Polygon",
                "MultiPolygon",
                "GeometryCollection",
            }
        ):
            raise ValueError(f"Feature {index} has an invalid geometry")
    return export_json(
        {"type": "FeatureCollection", "features": list(features)}, destination
    )
