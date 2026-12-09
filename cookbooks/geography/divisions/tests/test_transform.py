# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the divisions transform."""

from __future__ import annotations

from pathlib import Path

import importlib.util

_spec = importlib.util.spec_from_file_location(
    "divisions_transform", Path(__file__).resolve().parents[1] / "transform.py"
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset


def _row(**kwargs):
    base = {
        "code": "dhaka",
        "en_name": "Dhaka",
        "bn_name": "ঢাকা",
        "capital_en": "Dhaka",
    }
    base.update(kwargs)
    return base


def test_build_dataset_normalizes_and_types():
    out = build_dataset([_row()], {"language": "both"})
    assert out[0]["id"] == "dhaka"
    assert out[0]["type"] == "division"
    assert out[0]["name_bn"] == "ঢাকা"
    assert out[0]["capital"] == "Dhaka"


def test_language_en_drops_bn():
    out = build_dataset([_row()], {"language": "en"})
    assert "name_bn" not in out[0]


def test_dedup():
    rows = [_row(code="A"), _row(code="a")]
    assert (
        len(build_dataset(rows, {"language": "both", "remove_duplicates": True})) == 1
    )
    assert (
        len(build_dataset(rows, {"language": "both", "remove_duplicates": False})) == 2
    )
