# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Dataset provenance and publication gate checks."""

from __future__ import annotations

from typing import Any


def validate_provenance(
    metadata: dict[str, Any], *, require_verified: bool = False
) -> list[str]:
    errors: list[str] = []
    provenance = metadata.get("provenance")
    if not isinstance(provenance, dict):
        return ["provenance: expected object"]
    sources = provenance.get("sources")
    if not isinstance(sources, list):
        errors.append("provenance.sources: expected array")
        sources = []
    for index, source in enumerate(sources):
        if (
            not isinstance(source, dict)
            or not isinstance(source.get("name"), str)
            or not source["name"].strip()
        ):
            errors.append(f"provenance.sources[{index}]: source name is required")
    if require_verified or metadata.get("status") == "verified":
        if not any(isinstance(item, dict) and item.get("id") for item in sources):
            errors.append(
                "provenance.sources: verified datasets require a registered source ID"
            )
        if not provenance.get("verified_at"):
            errors.append("provenance.verified_at: required for verified datasets")
        license_info = metadata.get("license")
        if (
            not isinstance(license_info, dict)
            or license_info.get("status") != "approved"
        ):
            errors.append(
                "license.status: verified datasets require approved redistribution rights"
            )
    return errors
