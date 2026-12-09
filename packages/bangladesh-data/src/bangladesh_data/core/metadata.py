# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Dataset metadata publication predicates."""

from __future__ import annotations

from typing import Any
import re


def dataset_is_publishable(metadata: dict[str, Any]) -> bool:
    """Return whether the required publication metadata gates are satisfied.

    This is a structural check only; source identity, license compatibility and
    record accuracy still require review by maintainers.
    """
    if not isinstance(metadata, dict) or metadata.get("status") != "verified":
        return False
    license_info = metadata.get("license")
    provenance = metadata.get("provenance")
    if not isinstance(license_info, dict) or license_info.get("status") != "approved":
        return False
    if not (license_info.get("spdx_id") or license_info.get("text")):
        return False
    if not isinstance(provenance, dict) or not provenance.get("verified_at"):
        return False
    sources = provenance.get("sources")
    if not isinstance(sources, list) or not any(
        isinstance(source, dict) and isinstance(source.get("id"), str) and source["id"]
        for source in sources
    ):
        return False
    if not isinstance(metadata.get("record_schema"), dict):
        return False
    files = metadata.get("files")
    if not isinstance(files, list) or not files:
        return False
    return all(
        isinstance(item, dict)
        and isinstance(item.get("path"), str)
        and isinstance(item.get("sha256"), str)
        and re.fullmatch(r"[a-f0-9]{64}", item["sha256"]) is not None
        for item in files
    )
