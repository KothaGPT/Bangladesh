# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the country profile transform."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "profile_transform", Path(__file__).resolve().parents[1] / "transform.py"
)
_transform = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_transform)
build_dataset = _transform.build_dataset

FIXTURE = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "profile.json").read_text(
        encoding="utf-8"
    )
)


def test_single_canonical_record():
    out = build_dataset(FIXTURE, {"language": "both"})
    assert len(out) == 1
    rec = out[0]
    assert rec["id"] == "bangladesh"
    assert rec["type"] == "country"
    assert rec["name_bn"] == "বাংলাদেশ"
    assert rec["iso_a2"] == "BD"
    assert rec["capital_bn"] == "ঢাকা"
    assert rec["languages"][0]["code"] == "bn"


def test_language_en_drops_bn():
    out = build_dataset(FIXTURE, {"language": "en"})
    rec = out[0]
    assert "name_bn" not in rec
    assert all("name_bn" not in lang for lang in rec["languages"])


def test_requires_exactly_one_row():
    import pytest

    with pytest.raises(ValueError):
        build_dataset([], {"language": "both"})
