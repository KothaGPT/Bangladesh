# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the rivers transform."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "rivers_transform", Path(__file__).resolve().parents[1] / "transform.py"
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset


def _row(**kwargs):
    base = {
        "river_code": "padma",
        "en_name": "Padma",
        "bn_name": "পদ্মা",
        "wikidata_id": "Q100",
    }
    base.update(kwargs)
    return base


def test_build_dataset_maps_fields():
    out = build_dataset([_row()], {"language": "both"})
    assert out[0]["id"] == "padma"
    assert out[0]["type"] == "river"
    assert out[0]["qid"] == "Q100"


def test_missing_bn_omitted():
    out = build_dataset([_row(bn_name="")], {"language": "both"})
    assert "name_bn" not in out[0]


def test_dedup():
    rows = [_row(river_code="A"), _row(river_code="a")]
    assert (
        len(build_dataset(rows, {"language": "both", "remove_duplicates": True})) == 1
    )
