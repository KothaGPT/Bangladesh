# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the upazilas transform."""

from __future__ import annotations

from pathlib import Path

import importlib.util

_spec = importlib.util.spec_from_file_location(
    "upazilas_transform", Path(__file__).resolve().parents[1] / "transform.py"
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset


def _row(**kwargs):
    base = {
        "upazila_code": "dhaka-sadar",
        "en_name": "Dhaka Sadar",
        "bn_name": "ঢাকা সদর",
        "district_code": "dhaka",
    }
    base.update(kwargs)
    return base


def test_build_dataset_maps_parent():
    out = build_dataset([_row()], {"language": "both"})
    assert out[0]["id"] == "dhaka-sadar"
    assert out[0]["type"] == "upazila"
    assert out[0]["parent_id"] == "dhaka"


def test_missing_parent_is_omitted():
    out = build_dataset([_row(district_code="")], {"language": "both"})
    assert "parent_id" not in out[0]


def test_dedup():
    rows = [_row(upazila_code="A"), _row(upazila_code="a")]
    assert (
        len(build_dataset(rows, {"language": "both", "remove_duplicates": True})) == 1
    )
