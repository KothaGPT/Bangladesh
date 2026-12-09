# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the districts transform."""

from __future__ import annotations

from pathlib import Path

import importlib.util

_spec = importlib.util.spec_from_file_location(
    "districts_transform", Path(__file__).resolve().parents[1] / "transform.py"
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset


def _row(**kwargs):
    base = {
        "district_code": "dhaka",
        "en_name": "Dhaka",
        "bn_name": "ঢাকা",
        "division_code": "dhaka",
    }
    base.update(kwargs)
    return base


def test_build_dataset_maps_parent():
    out = build_dataset([_row()], {"language": "both"})
    assert out[0]["id"] == "dhaka"
    assert out[0]["type"] == "district"
    assert out[0]["parent_id"] == "dhaka"


def test_missing_parent_is_omitted():
    out = build_dataset([_row(division_code="")], {"language": "both"})
    assert "parent_id" not in out[0]


def test_dedup():
    rows = [_row(district_code="A"), _row(district_code="a")]
    assert (
        len(build_dataset(rows, {"language": "both", "remove_duplicates": True})) == 1
    )
