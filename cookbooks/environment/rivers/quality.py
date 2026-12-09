# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Recipe-specific quality checks for rivers."""

from __future__ import annotations

from typing import Any


def run_quality(
    records: list[dict[str, Any]],
    parameters: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, list[str]]:
    """Return ``{"errors": [...], "warnings": [...]}`` for this dataset."""
    errors: list[str] = []
    warnings: list[str] = []
    if not records:
        errors.append("dataset contains no records")
    missing_bn = sum(1 for r in records if not r.get("name_bn"))
    if missing_bn:
        warnings.append(f"{missing_bn} record(s) lack a Bengali name")
    return {"errors": errors, "warnings": warnings}
