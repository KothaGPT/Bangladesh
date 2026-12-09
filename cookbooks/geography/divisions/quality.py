# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Recipe-specific quality checks for divisions."""

from __future__ import annotations

from typing import Any


def run_quality(
    records: list[dict[str, Any]],
    parameters: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, list[str]]:
    """Return {"errors": [...], "warnings": [...]} for this dataset."""
    errors: list[str] = []
    warnings: list[str] = []
    if not records:
        errors.append("dataset contains no records")
    return {"errors": errors, "warnings": warnings}
