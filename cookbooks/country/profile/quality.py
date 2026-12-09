# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Recipe-specific quality checks for the country profile."""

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
    if len(records) != 1:
        errors.append(
            f"country profile must contain exactly 1 record, got {len(records)}"
        )
    elif records[0].get("id") != "bangladesh":
        errors.append("country profile record id must be 'bangladesh'")
    return {"errors": errors, "warnings": warnings}
