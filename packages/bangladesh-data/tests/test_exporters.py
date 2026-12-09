# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from __future__ import annotations

import csv
import json

import pytest

from bangladesh_data.exporters import export_dataset, export_geojson


def test_json_export_preserves_bengali_and_is_parseable(tmp_path):
    destination = tmp_path / "nested" / "records.json"
    rows = [{"name": "বাংলাদেশ"}]
    export_dataset(rows, destination)
    assert json.loads(destination.read_text(encoding="utf-8")) == rows


def test_csv_export_json_encodes_nested_values(tmp_path):
    destination = tmp_path / "records.csv"
    export_dataset(
        [{"id": "1", "name": {"bn": "ঢাকা", "en": "Dhaka"}}], destination, "csv"
    )
    with destination.open(encoding="utf-8-sig", newline="") as stream:
        row = next(csv.DictReader(stream))
    assert json.loads(row["name"]) == {"bn": "ঢাকা", "en": "Dhaka"}


def test_csv_export_rejects_scalar_records(tmp_path):
    with pytest.raises(TypeError):
        export_dataset(["not-a-row"], tmp_path / "bad.csv", "csv")


def test_geojson_export_requires_feature_shape(tmp_path):
    destination = tmp_path / "features.geojson"
    export_geojson(
        [{"type": "Feature", "geometry": None, "properties": {"name": "ঢাকা"}}],
        destination,
    )
    payload = json.loads(destination.read_text(encoding="utf-8"))
    assert payload["type"] == "FeatureCollection"
    with pytest.raises(ValueError):
        export_geojson(
            [
                {
                    "type": "Feature",
                    "geometry": {"type": "NotGeometry"},
                    "properties": {},
                }
            ],
            destination,
        )


def test_unsupported_export_format_is_explicit(tmp_path):
    with pytest.raises(ValueError, match="Unsupported export format"):
        export_dataset([], tmp_path / "data.bin", "bin")
