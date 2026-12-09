# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import json

from bangladesh_catalog.geography import validate_geography_integrity


def _write_dataset(root, dataset_id, domain, files):
    folder = root / dataset_id.replace("bd.", "").replace(".", "/")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "dataset.json").write_text(
        json.dumps(
            {
                "id": dataset_id,
                "name": {"en": dataset_id},
                "domain": domain,
                "version": "1.0.0",
                "status": "unverified",
                "provenance": {"sources": []},
                "license": {"status": "pending_review"},
                "files": files,
            }
        ),
        encoding="utf-8",
    )
    return folder


def _square(lon=90.3, lat=23.8, size=0.1):
    return [
        [
            [lon, lat],
            [lon + size, lat],
            [lon + size, lat + size],
            [lon, lat + size],
            [lon, lat],
        ]
    ]


def _feature(feature_id, boundary_type, parent_id=None, lon=90.3, lat=23.8):
    props = {"id": feature_id, "type": boundary_type}
    if parent_id is not None:
        props["parent_id"] = parent_id
    return {
        "type": "Feature",
        "properties": props,
        "geometry": {"type": "Polygon", "coordinates": _square(lon, lat)},
    }


def _geojson(path, features):
    path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}),
        encoding="utf-8",
    )


def test_matching_boundaries_produce_no_warnings(tmp_path):
    root = tmp_path / "datasets"
    _write_dataset(root, "bd.geography.divisions", "geography", [])
    div_meta = root / "geography" / "divisions" / "dataset.json"
    _write_admin = None
    (root / "geography" / "divisions" / "records.json").write_text(
        json.dumps([{"id": "dhaka", "type": "division", "name_en": "Dhaka"}]),
        encoding="utf-8",
    )
    dmeta = json.loads(div_meta.read_text())
    dmeta["files"] = [{"path": "records.json", "format": "json", "canonical": True}]
    div_meta.write_text(json.dumps(dmeta))

    admin = _write_dataset(root, "bd.geography.districts", "geography", [])
    (admin / "records.json").write_text(
        json.dumps(
            [
                {
                    "id": "dhaka",
                    "type": "district",
                    "parent_id": "dhaka",
                    "name_en": "Dhaka",
                },
                {
                    "id": "chittagong",
                    "type": "district",
                    "parent_id": "dhaka",
                    "name_en": "Chittagong",
                },
            ]
        ),
        encoding="utf-8",
    )
    # Register records.json as a file entry so it is discovered as admin data.
    meta = json.loads((admin / "dataset.json").read_text())
    meta["files"] = [{"path": "records.json", "format": "json", "canonical": True}]
    (admin / "dataset.json").write_text(json.dumps(meta))

    bounds = _write_dataset(root, "bd.geography.district-boundaries", "geography", [])
    _geojson(
        bounds / "boundaries.geojson",
        [
            _feature("dhaka", "district_boundary"),
            _feature("chittagong", "district_boundary", lon=91.8, lat=22.3),
        ],
    )
    meta = json.loads((bounds / "dataset.json").read_text())
    meta["files"] = [
        {"path": "boundaries.geojson", "format": "geojson", "canonical": True}
    ]
    (bounds / "dataset.json").write_text(json.dumps(meta))

    assert validate_geography_integrity(root) == []


def test_missing_ids_duplicates_and_coverage_gaps_are_reported(tmp_path):
    root = tmp_path / "datasets"
    admin = _write_dataset(root, "bd.geography.divisions", "geography", [])
    (admin / "records.json").write_text(
        json.dumps(
            [
                {"id": "dhaka", "type": "division", "name_en": "Dhaka"},
                {"id": "chittagong", "type": "division", "name_en": "Chittagong"},
            ]
        ),
        encoding="utf-8",
    )
    meta = json.loads((admin / "dataset.json").read_text())
    meta["files"] = [{"path": "records.json", "format": "json", "canonical": True}]
    (admin / "dataset.json").write_text(json.dumps(meta))

    bounds = _write_dataset(root, "bd.geography.division-boundaries", "geography", [])
    no_id = _feature("x", "division_boundary")
    no_id["properties"].pop("id")
    _geojson(
        bounds / "boundaries.geojson",
        [
            _feature("dhaka", "division_boundary"),
            _feature("dhaka", "division_boundary", lon=91.0),
            _feature("unknown-division", "division_boundary", lon=91.5),
            no_id,
        ],
    )
    meta = json.loads((bounds / "dataset.json").read_text())
    meta["files"] = [
        {"path": "boundaries.geojson", "format": "geojson", "canonical": True}
    ]
    (bounds / "dataset.json").write_text(json.dumps(meta))

    warnings = validate_geography_integrity(root)
    text = "\n".join(warnings)
    assert "lack a stable properties.id" in text
    assert "duplicate feature ids" in text
    assert "no 'division' admin record" in text
    assert "admin records have no boundary feature" in text
    assert "chittagong" in text


def test_out_of_bbox_and_bad_geometry_are_flagged(tmp_path):
    root = tmp_path / "datasets"
    bounds = _write_dataset(root, "bd.geography.division-boundaries", "geography", [])
    bad = {
        "type": "Feature",
        "properties": {"id": "nowhere", "type": "division_boundary"},
        "geometry": {"type": "Point", "coordinates": [0, 0]},
    }
    far = _feature("far", "division_boundary", lon=10.0, lat=10.0)
    _geojson(bounds / "boundaries.geojson", [bad, far])
    meta = json.loads((bounds / "dataset.json").read_text())
    meta["files"] = [
        {"path": "boundaries.geojson", "format": "geojson", "canonical": True}
    ]
    (bounds / "dataset.json").write_text(json.dumps(meta))

    text = "\n".join(validate_geography_integrity(root))
    assert "not Features with" in text or "Polygon/MultiPolygon" in text
    assert "outside the Bangladesh bounding box" in text


def test_unmapped_boundary_type_is_reported(tmp_path):
    root = tmp_path / "datasets"
    bounds = _write_dataset(
        root, "bd.geography.subdistrict-boundaries", "geography", []
    )
    feat = _feature("thana-1", "subdistrict_boundary")
    _geojson(bounds / "boundaries.geojson", [feat])
    meta = json.loads((bounds / "dataset.json").read_text())
    meta["files"] = [
        {"path": "boundaries.geojson", "format": "geojson", "canonical": True}
    ]
    (bounds / "dataset.json").write_text(json.dumps(meta))

    text = "\n".join(validate_geography_integrity(root))
    assert "no matching administrative dataset" in text


def test_missing_root_returns_message(tmp_path):
    warnings = validate_geography_integrity(tmp_path / "nope")
    assert warnings and "not a directory" in warnings[0]


def test_invalid_max_file_bytes_rejected(tmp_path):
    import pytest

    with pytest.raises(ValueError):
        validate_geography_integrity(tmp_path, max_file_bytes=0)


def _write_admin_dataset(root, dataset_id, records):
    folder = _write_dataset(root, dataset_id, "geography", [])
    (folder / "records.json").write_text(json.dumps(records), encoding="utf-8")
    meta = json.loads((folder / "dataset.json").read_text())
    meta["files"] = [{"path": "records.json", "format": "json", "canonical": True}]
    (folder / "dataset.json").write_text(json.dumps(meta))
    return folder


def test_admin_hierarchy_reports_missing_and_unknown_parents(tmp_path):
    root = tmp_path / "datasets"
    _write_admin_dataset(
        root,
        "bd.geography.divisions",
        [{"id": "dhaka", "type": "division", "name_en": "Dhaka"}],
    )
    _write_admin_dataset(
        root,
        "bd.geography.districts",
        [
            {"id": "dhaka", "type": "district", "parent_id": "dhaka"},
            {"id": "orphan", "type": "district", "parent_id": "no-such-division"},
        ],
    )

    text = "\n".join(validate_geography_integrity(root))
    assert "admin type 'district'" in text
    assert "no-such-division" in text


def test_admin_hierarchy_reports_missing_parent_id(tmp_path):
    root = tmp_path / "datasets"
    _write_admin_dataset(
        root,
        "bd.geography.divisions",
        [{"id": "dhaka", "type": "division"}],
    )
    _write_admin_dataset(
        root,
        "bd.geography.districts",
        [
            {"id": "dhaka", "type": "district", "parent_id": "dhaka"},
            {"id": "norole", "type": "district"},
        ],
    )

    text = "\n".join(validate_geography_integrity(root))
    assert "lack parent_id" in text
    assert "norole" in text


def test_admin_hierarchy_clean_chain_produces_no_warnings(tmp_path):
    root = tmp_path / "datasets"
    _write_admin_dataset(
        root, "bd.geography.divisions", [{"id": "dhaka", "type": "division"}]
    )
    _write_admin_dataset(
        root,
        "bd.geography.districts",
        [{"id": "dhaka", "type": "district", "parent_id": "dhaka"}],
    )
    assert validate_geography_integrity(root) == []
