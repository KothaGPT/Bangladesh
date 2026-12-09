# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the district-population-history transform."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "district_population_history_transform",
    Path(__file__).resolve().parents[1] / "transform.py",
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset


def _row(**kwargs):
    base = {
        "code": "sample",
        "en_name": "Sample",
        "bn_name": "নমুনা",
        "wikidata_id": "Q1",
    }
    for extra in ["district", "population", "year"]:
        base[extra] = "1" if extra in ("population", "year", "founded_year") else "x"
    base.update(kwargs)
    return base


def test_build_dataset_normalizes_and_types():
    out = build_dataset([_row()], {"language": "both"})
    assert out[0]["type"] == "district_population"
    assert out[0]["name_en"]
    assert out[0]["id"]


def test_language_en_drops_bn():
    out = build_dataset([_row()], {"language": "en"})
    assert "name_bn" not in out[0]


def test_dedup():
    rows = [_row(code="A"), _row(code="a")]
    assert (
        len(build_dataset(rows, {"language": "both", "remove_duplicates": True})) == 1
    )
