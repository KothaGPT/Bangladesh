# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the unions transform."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "unions_transform", Path(__file__).resolve().parents[1] / "transform.py"
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset


def _row(**kwargs):
    base = {
        "union_code": "dhaka-sadar-1",
        "en_name": "Dhaka Sadar 1",
        "bn_name": "ঢাকা সদর ১",
        "upazila_code": "dhaka-sadar",
    }
    base.update(kwargs)
    return base


def test_build_dataset_maps_parent():
    out = build_dataset([_row()], {"language": "both"})
    assert out[0]["id"] == "dhaka-sadar-1"
    assert out[0]["type"] == "union"
    assert out[0]["parent_id"] == "dhaka-sadar"


def test_missing_parent_is_omitted():
    out = build_dataset([_row(upazila_code="")], {"language": "both"})
    assert "parent_id" not in out[0]


def test_dedup():
    rows = [_row(union_code="A"), _row(union_code="a")]
    assert (
        len(build_dataset(rows, {"language": "both", "remove_duplicates": True})) == 1
    )
