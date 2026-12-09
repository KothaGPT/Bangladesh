# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from __future__ import annotations

import json

import pytest

from bangladesh_catalog import create_dataset_from_file


def test_importer_creates_unverified_dataset_and_payload(tmp_path):
    source = tmp_path / "source.csv"
    source.write_text("id,name\n1,Dhaka\n", encoding="utf-8")
    dataset_root = tmp_path / "datasets"

    created = create_dataset_from_file(
        source,
        dataset_root,
        dataset_id="bd.geography.divisions",
        name_en="Divisions",
        name_bn="বিভাগসমূহ",
    )

    metadata = json.loads((created / "dataset.json").read_text(encoding="utf-8"))
    records = json.loads((created / "records.json").read_text(encoding="utf-8"))
    assert metadata["status"] == "unverified"
    assert metadata["license"]["status"] == "pending_review"
    assert metadata["files"][0]["records"] == 1
    assert records == [{"id": "1", "name": "Dhaka"}]


def test_importer_never_overwrites_existing_dataset(tmp_path):
    source = tmp_path / "records.json"
    source.write_text("[]", encoding="utf-8")
    root = tmp_path / "datasets"
    create_dataset_from_file(
        source, root, dataset_id="bd.test.records", name_en="Records"
    )
    with pytest.raises(FileExistsError):
        create_dataset_from_file(
            source, root, dataset_id="bd.test.records", name_en="Records"
        )


def test_importer_rejects_invalid_dataset_id(tmp_path):
    source = tmp_path / "records.json"
    source.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError):
        create_dataset_from_file(
            source, tmp_path / "datasets", dataset_id="../../data", name_en="Records"
        )


def test_import_rejects_non_http_source_url(tmp_path):
    source = tmp_path / "records.json"
    source.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="absolute HTTP"):
        create_dataset_from_file(
            source,
            tmp_path / "datasets",
            dataset_id="bd.test.records",
            name_en="Records",
            source_url="file:///etc/passwd",
        )
