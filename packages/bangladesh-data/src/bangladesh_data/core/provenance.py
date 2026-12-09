# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Helpers for explicit source attribution metadata."""

from __future__ import annotations
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def provenance_summary(metadata: dict[str, Any]) -> dict[str, Any]:
    provenance = metadata.get("provenance") or {}
    return {
        "sources": provenance.get("sources", []),
        "verified_at": provenance.get("verified_at"),
        "verification_notes": provenance.get("verification_notes"),
    }
