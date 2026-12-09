# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import json
import pytest
from bangladesh_catalog import build_catalog


def test_empty_catalog_builds(tmp_path):
    (tmp_path / "datasets").mkdir()
    out = build_catalog(tmp_path / "datasets", tmp_path / "out")
    assert out["count"] == 0


def test_dataset_metadata_is_validated(tmp_path):
    root = tmp_path / "datasets"
    folder = root / "geography" / "divisions"
    folder.mkdir(parents=True)
    (folder / "dataset.json").write_text(
        json.dumps(
            {
                "id": "bd.geography.divisions",
                "name": {"en": "Divisions"},
                "domain": "geography",
                "version": "1.0.0",
                "status": "unverified",
                "provenance": {"sources": []},
                "license": {"status": "pending_review"},
                "files": [],
            }
        ),
        encoding="utf-8",
    )
    result = build_catalog(root, tmp_path / "out")
    assert result["count"] == 1


def test_invalid_metadata_fails_strict_mode(tmp_path):
    folder = tmp_path / "datasets" / "bad"
    folder.mkdir(parents=True)
    (folder / "dataset.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        build_catalog(tmp_path / "datasets", tmp_path / "out")


def test_verified_dataset_requires_approved_license_and_source(tmp_path):
    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "verified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "files": [],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(ValueError, match="verified datasets require"):
        build_catalog(root, tmp_path / "out")


def test_declared_record_count_is_checked(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    (folder / "records.json").write_text('[{"id":"one"}]', encoding="utf-8")
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "files": [{"path": "records.json", "format": "json", "records": 2}],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    assert any("record count mismatch" in e for e in validate_dataset_tree(root))


def test_record_schema_validates_records(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "geo"
    folder.mkdir(parents=True)
    (folder / "records.json").write_text(
        '[{"id":"ok"},{"name":"missing id"}]', encoding="utf-8"
    )
    (folder / "record.schema.json").write_text(
        json.dumps(
            {
                "type": "object",
                "required": ["id"],
                "properties": {"id": {"type": "string"}},
            }
        ),
        encoding="utf-8",
    )
    metadata = {
        "id": "bd.geo.records",
        "name": {"en": "Records"},
        "domain": "geo",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "record_schema": {"path": "record.schema.json"},
        "files": [{"path": "records.json", "format": "json", "records": 2}],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    errors = validate_dataset_tree(root)
    assert any("records.json[1]" in error for error in errors)


def test_record_schema_path_traversal_is_rejected(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "geo"
    folder.mkdir(parents=True)
    metadata = {
        "id": "bd.geo.records",
        "name": {"en": "Records"},
        "domain": "geo",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "record_schema": {"path": "../schema.json"},
        "files": [],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    errors = validate_dataset_tree(root)
    assert any("unsafe record schema path" in error for error in errors)


def test_catalog_manifest_loads_through_bangladesh_data(tmp_path):
    import hashlib
    from bangladesh_data import BangladeshData

    source = tmp_path / "datasets"
    folder = source / "geography" / "divisions"
    folder.mkdir(parents=True)
    records = [{"id": "BD-DHA", "name": {"en": "Dhaka", "bn": "ঢাকা"}}]
    payload = json.dumps(records, ensure_ascii=False).encode("utf-8")
    (folder / "divisions.json").write_bytes(payload)
    record_schema = {
        "type": "object",
        "required": ["id", "name"],
        "properties": {"id": {"type": "string"}, "name": {"type": "object"}},
    }
    (folder / "record.schema.json").write_text(
        json.dumps(record_schema), encoding="utf-8"
    )
    metadata = {
        "id": "bd.geography.divisions",
        "name": {"en": "Divisions", "bn": "বিভাগসমূহ"},
        "domain": "geography",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "record_schema": {"path": "record.schema.json"},
        "files": [
            {
                "path": "divisions.json",
                "format": "json",
                "sha256": hashlib.sha256(payload).hexdigest(),
                "records": 1,
                "canonical": True,
            }
        ],
    }
    (folder / "dataset.json").write_text(
        json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
    )

    build_catalog(source, tmp_path / "catalog")
    data = BangladeshData(
        data_dir=source, manifest_path=tmp_path / "catalog" / "manifest.json"
    )
    assert data.get_divisions() == records
    assert data.domain("geography").get("divisions") == records


def test_duplicate_record_ids_are_rejected(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    (folder / "records.json").write_text(
        '[{"id":"same"},{"id":"same"}]', encoding="utf-8"
    )
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "files": [{"path": "records.json", "format": "json", "records": 2}],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    assert any("duplicate record id" in error for error in validate_dataset_tree(root))


def test_verified_dataset_requires_record_schema(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "verified",
        "provenance": {
            "sources": [{"id": "bd.source.example", "name": "Example"}],
            "verified_at": "2026-01-01T00:00:00Z",
        },
        "license": {"status": "approved", "spdx_id": "MIT"},
        "files": [],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    errors = validate_dataset_tree(root, sources_file=None)
    assert any("require a record_schema" in error for error in errors)


def test_non_strict_catalog_skips_unreadable_metadata(tmp_path):
    root = tmp_path / "datasets"
    root.mkdir()
    (root / "dataset.json").write_text("{broken", encoding="utf-8")
    result = build_catalog(root, tmp_path / "out", strict=False)
    assert result["count"] == 0
    assert result["validation_errors"]


def test_validator_enforces_payload_size_limit(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    (folder / "records.json").write_text('[{"id":"one"}]', encoding="utf-8")
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "files": [{"path": "records.json", "format": "json"}],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    errors = validate_dataset_tree(root, max_file_bytes=2)
    assert any("exceeds configured limit" in error for error in errors)


def test_external_record_schema_references_are_rejected(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    (folder / "records.json").write_text('[{"id":"one"}]', encoding="utf-8")
    (folder / "record.schema.json").write_text(
        json.dumps(
            {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "$ref": "https://example.invalid/schema.json",
            }
        ),
        encoding="utf-8",
    )
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "record_schema": {"path": "record.schema.json"},
        "files": [{"path": "records.json", "format": "json"}],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    errors = validate_dataset_tree(root)
    assert any(
        "external JSON Schema references are not allowed" in error for error in errors
    )


def test_verified_dataset_file_requires_checksum(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    (folder / "records.json").write_text('[{"id":"one"}]', encoding="utf-8")
    (folder / "record.schema.json").write_text(
        json.dumps({"type": "object"}), encoding="utf-8"
    )
    (root / "sources.yaml").write_text(
        "version: 1\nsources:\n  - id: bbs\n    name: BBS\n    url: https://bbs.gov.bd\n    license:\n      status: approved\n      spdx_id: CC-BY-4.0\n",
        encoding="utf-8",
    )
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "verified",
        "provenance": {
            "sources": [{"id": "bbs", "name": "BBS"}],
            "verified_at": "2026-01-01T00:00:00Z",
        },
        "license": {"status": "approved", "spdx_id": "CC-BY-4.0"},
        "record_schema": {"path": "record.schema.json"},
        "files": [{"path": "records.json", "format": "json"}],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    errors = validate_dataset_tree(root, sources_file=root / "sources.yaml")
    assert any("requires SHA-256" in error for error in errors)


def test_validator_enforces_metadata_size_limit(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    (folder / "dataset.json").write_text(" " * 128, encoding="utf-8")
    errors = validate_dataset_tree(root, max_file_bytes=1024)
    assert (
        any("exceeds configured limit of 4194304 bytes" in error for error in errors)
        is False
    )
    # The metadata limit is an independent fixed policy (4 MiB).
    (folder / "dataset.json").write_text(" " * (4 * 1024 * 1024 + 1), encoding="utf-8")
    errors = validate_dataset_tree(root)
    assert any("exceeds configured limit of 4194304 bytes" in error for error in errors)


def test_validator_enforces_record_schema_size_limit(tmp_path):
    from bangladesh_catalog.validation import validate_dataset_tree

    root = tmp_path / "datasets"
    folder = root / "sample"
    folder.mkdir(parents=True)
    (folder / "record.schema.json").write_text(
        " " * (4 * 1024 * 1024 + 1), encoding="utf-8"
    )
    metadata = {
        "id": "bd.sample.records",
        "name": {"en": "Records"},
        "domain": "sample",
        "version": "1.0.0",
        "status": "unverified",
        "provenance": {"sources": []},
        "license": {"status": "pending_review"},
        "record_schema": {"path": "record.schema.json"},
        "files": [],
    }
    (folder / "dataset.json").write_text(json.dumps(metadata), encoding="utf-8")
    errors = validate_dataset_tree(root)
    assert any(
        "invalid record schema" in error and "exceeds configured limit" in error
        for error in errors
    )
