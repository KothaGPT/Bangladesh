# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import json
from typing import Any

import pytest
from bangladesh_data import BangladeshData, DatasetIntegrityError, InvalidDatasetError
from bangladesh_data.core.integrity import sha256_bytes


def test_country_localization():
    assert BangladeshData().country().name == "বাংলাদেশ"
    assert BangladeshData(language="en-BD").country().name == "Bangladesh"


def test_empty_registry_has_no_claimed_dataset():
    assert BangladeshData().list_datasets() == []
    assert BangladeshData().get_divisions() == []


def test_external_dataset_is_loaded_and_filtered(tmp_path):
    records = [{"id": "d1", "parent_id": "v1"}, {"id": "d2", "parent_id": "v2"}]
    payload = json.dumps(records).encode()
    (tmp_path / "districts.json").write_bytes(payload)
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "id": "bd.geography.districts",
                        "path": "districts.json",
                        "format": "json",
                        "sha256": sha256_bytes(payload),
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    bd = BangladeshData(data_dir=tmp_path)
    assert bd.get_districts("v1") == records[:1]


def test_checksum_mismatch_fails_closed(tmp_path):
    (tmp_path / "data.json").write_text("[]", encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "id": "bd.test.records",
                        "path": "data.json",
                        "format": "json",
                        "sha256": "0" * 64,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(DatasetIntegrityError):
        BangladeshData(data_dir=tmp_path).get_dataset("bd.test.records")


def test_path_traversal_is_rejected(tmp_path):
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {"datasets": [{"id": "bd.test.records", "path": "../outside.json"}]}
        ),
        encoding="utf-8",
    )
    with pytest.raises(InvalidDatasetError):
        BangladeshData(data_dir=tmp_path)


def test_domain_view_filters_registered_dataset(tmp_path):
    (tmp_path / "districts.json").write_text('[{"id":"d1"}]', encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {"datasets": [{"id": "bd.geography.districts", "path": "districts.json"}]}
        ),
        encoding="utf-8",
    )
    bd = BangladeshData(data_dir=tmp_path)
    assert bd.domains() == ["geography"]
    assert bd.domain("geo").get("districts") == [{"id": "d1"}]


def test_domain_name_is_validated(tmp_path):
    with pytest.raises(ValueError):
        BangladeshData().domain("../secret")


def test_manifest_path_can_be_separate_from_data_directory(tmp_path):
    import json

    data_dir = tmp_path / "payloads"
    data_dir.mkdir()
    (data_dir / "records.json").write_text('[{"id":"ok"}]', encoding="utf-8")
    manifest_dir = tmp_path / "generated"
    manifest_dir.mkdir()
    manifest = {
        "manifest_version": "1.0.0",
        "datasets": [
            {"id": "bd.test.records", "path": "records.json", "format": "json"}
        ],
    }
    manifest_path = manifest_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    assert BangladeshData(data_dir=data_dir, manifest_path=manifest_path).get_dataset(
        "bd.test.records"
    ) == [{"id": "ok"}]


def test_dataset_ids_reject_non_ascii_and_malformed_values(tmp_path):
    from bangladesh_data import InvalidDatasetError

    (tmp_path / "data.json").write_text("[]", encoding="utf-8")
    for dataset_id in [
        "bd.ভূগোল.divisions",
        "BD.geo.divisions",
        "bd.geo",
        "bd..records",
    ]:
        (tmp_path / "manifest.json").write_text(
            json.dumps({"datasets": [{"id": dataset_id, "path": "data.json"}]}),
            encoding="utf-8",
        )
        with pytest.raises(InvalidDatasetError):
            BangladeshData(data_dir=tmp_path)


def test_dataset_metadata_is_defensively_copied(tmp_path):
    import json

    (tmp_path / "records.json").write_text("[]", encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "id": "bd.test.records",
                        "path": "records.json",
                        "name": {"bn": "নাম"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    data = BangladeshData(data_dir=tmp_path)
    exposed = data.get_dataset_metadata("bd.test.records")
    exposed["name"]["bn"] = "mutated"
    assert data.get_dataset_metadata("bd.test.records")["name"]["bn"] == "নাম"


def test_domain_convenience_properties_use_manifest(tmp_path):
    import json

    datasets = {
        "divisions.json": [{"id": "BD-DHA", "name": {"bn": "ঢাকা"}}],
        "districts.json": [{"id": "BD-DHA-DHK", "parent_id": "BD-DHA"}],
        "postal.json": [{"code": "1000", "post_office_bn": "ঢাকা জিপিও"}],
        "addresses.json": [{"id": "a1", "formatted_bn": "ঢাকা, বাংলাদেশ"}],
    }
    entries = []
    for filename, records in datasets.items():
        (tmp_path / filename).write_text(
            json.dumps(records, ensure_ascii=False), encoding="utf-8"
        )
        dataset_id = {
            "divisions.json": "bd.geography.divisions",
            "districts.json": "bd.geography.districts",
            "postal.json": "bd.postal.codes",
            "addresses.json": "bd.address.records",
        }[filename]
        entries.append({"id": dataset_id, "path": filename})
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": entries}), encoding="utf-8"
    )
    bd = BangladeshData(data_dir=tmp_path)
    assert bd.geo.divisions()[0]["id"] == "BD-DHA"
    assert bd.geography.districts("BD-DHA")[0]["id"] == "BD-DHA-DHK"
    assert bd.postal.lookup("1000")[0]["post_office_bn"] == "ঢাকা জিপিও"
    assert bd.address.search("বাংলাদেশ")[0]["id"] == "a1"


def test_dataset_file_size_limit_is_enforced(tmp_path):
    from bangladesh_data import DatasetTooLargeError

    (tmp_path / "records.json").write_text("[]", encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": [{"id": "bd.test.records", "path": "records.json"}]}),
        encoding="utf-8",
    )
    with pytest.raises(DatasetTooLargeError):
        BangladeshData(data_dir=tmp_path, max_file_bytes=1).get_dataset(
            "bd.test.records"
        )


def test_data_directory_and_manifest_can_be_configured_from_environment(
    tmp_path, monkeypatch
):
    (tmp_path / "records.json").write_text("[]", encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps({"datasets": [{"id": "bd.test.records", "path": "records.json"}]}),
        encoding="utf-8",
    )
    monkeypatch.setenv("BANGLADESH_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("BANGLADESH_DATA_MANIFEST", str(manifest))
    assert BangladeshData().get_dataset("bd.test.records") == []


def test_domain_view_cannot_read_a_different_domain(tmp_path):
    (tmp_path / "records.json").write_text("[]", encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": [{"id": "bd.postal.codes", "path": "records.json"}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="does not belong to domain"):
        BangladeshData(data_dir=tmp_path).domain("geography").get("bd.postal.codes")


def test_verified_runtime_manifest_entry_requires_sha256(tmp_path):
    (tmp_path / "records.json").write_text("[]", encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "id": "bd.test.records",
                        "path": "records.json",
                        "status": "verified",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(InvalidDatasetError, match="require sha256"):
        BangladeshData(data_dir=tmp_path)


def test_verify_checksums_requires_boolean(tmp_path):
    with pytest.raises(ValueError, match="verify_checksums"):
        BangladeshData(data_dir=tmp_path, verify_checksums="false")  # type: ignore[arg-type]


def _load_with_format(
    tmp_path, filename, content, fmt, *, dataset_id="bd.test.records"
):
    (tmp_path / filename).write_bytes(
        content if isinstance(content, bytes) else content.encode("utf-8")
    )
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": [{"id": dataset_id, "path": filename, "format": fmt}]}),
        encoding="utf-8",
    )
    return BangladeshData(data_dir=tmp_path).get_dataset(dataset_id)


def test_registry_loads_csv_and_yaml_formats(tmp_path):
    assert _load_with_format(tmp_path, "records.csv", "id,name\n1,ঢাকা\n", "csv") == [
        {"id": "1", "name": "ঢাকা"}
    ]
    assert _load_with_format(
        tmp_path, "records.yaml", "- id: 1\n  name: ঢাকা\n", "yaml"
    ) == [{"id": 1, "name": "ঢাকা"}]


def test_registry_rejects_duplicate_csv_columns(tmp_path):
    from bangladesh_data import InvalidDatasetError

    with pytest.raises(InvalidDatasetError, match="duplicate column"):
        _load_with_format(tmp_path, "records.csv", "id,id\n1,2\n", "csv")


def test_registry_rejects_csv_rows_with_inconsistent_column_count(tmp_path):
    from bangladesh_data import InvalidDatasetError

    with pytest.raises(InvalidDatasetError, match="columns at line"):
        _load_with_format(tmp_path, "records.csv", "id,name\n1\n", "csv")


def test_manifest_size_limit_is_enforced(tmp_path):
    from bangladesh_data import DatasetTooLargeError
    from bangladesh_data.core.registry import DatasetRegistry

    (tmp_path / "manifest.json").write_text("{" + " " * 128, encoding="utf-8")
    with pytest.raises(DatasetTooLargeError, match="manifest"):
        DatasetRegistry(tmp_path, max_manifest_bytes=32)


def test_declared_record_count_is_verified_at_load_time(tmp_path):
    from bangladesh_data import DatasetIntegrityError

    (tmp_path / "records.json").write_text('[{"id":"one"}]', encoding="utf-8")
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {"id": "bd.test.records", "path": "records.json", "records": 2}
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(DatasetIntegrityError, match="Record count mismatch"):
        BangladeshData(data_dir=tmp_path).get_dataset("bd.test.records")


def test_verified_runtime_entry_requires_provenance_and_approved_license(tmp_path):
    (tmp_path / "records.json").write_text("[]", encoding="utf-8")
    from bangladesh_data.core.integrity import sha256_bytes

    digest = sha256_bytes(b"[]")
    base: dict[str, Any] = {
        "id": "bd.test.records",
        "path": "records.json",
        "status": "verified",
        "sha256": digest,
    }
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": [base]}), encoding="utf-8"
    )
    with pytest.raises(InvalidDatasetError, match="approved license"):
        BangladeshData(data_dir=tmp_path)

    base["license"] = {"status": "approved", "spdx_id": "CC-BY-4.0"}
    base["provenance"] = {
        "verified_at": "2026-11-30T00:00:00Z",
        "sources": [{"id": "bbs", "name": "BBS"}],
    }
    (tmp_path / "manifest.json").write_text(
        json.dumps({"datasets": [base]}), encoding="utf-8"
    )
    assert BangladeshData(data_dir=tmp_path).get_dataset("bd.test.records") == []
