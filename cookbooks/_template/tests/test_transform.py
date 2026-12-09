# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the template transform."""

from __future__ import annotations

from pathlib import Path

import importlib.util

_spec = importlib.util.spec_from_file_location(
    "template_transform", Path(__file__).resolve().parents[1] / "transform.py"
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset


def test_build_dataset_maps_ids():
    rows = [{"id": "Foo Bar", "name_en": "Foo", "name_bn": "ফু"}]
    out = build_dataset(rows, {"language": "both"})
    assert out[0]["id"] == "foo-bar"
    assert out[0]["name_bn"] == "ফু"


def test_deduplication():
    rows = [{"id": "a", "name_en": "A"}, {"id": "A", "name_en": "A2"}]
    out = build_dataset(rows, {"language": "en", "remove_duplicates": True})
    assert len(out) == 1
