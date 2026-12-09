# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Unicode-aware search over installed dataset metadata."""

from __future__ import annotations

import unicodedata
from typing import Any


def search_metadata(
    records: list[dict[str, Any]], query: str, limit: int | None = None
) -> list[dict[str, Any]]:
    if not isinstance(query, str):
        raise TypeError("query must be a string")
    if limit is not None and limit < 1:
        raise ValueError("limit must be positive or None")
    needle = unicodedata.normalize("NFC", query).casefold().strip()
    if not needle:
        return []
    found: list[dict[str, Any]] = []
    for record in records:
        values = [str(record.get("id", "")), str(record.get("domain", ""))]
        for field in ("name", "description"):
            localized = record.get(field)
            if isinstance(localized, dict):
                values.extend(
                    str(value) for value in localized.values() if isinstance(value, str)
                )
        if any(
            needle in unicodedata.normalize("NFC", value).casefold() for value in values
        ):
            found.append(record)
            if limit is not None and len(found) >= limit:
                break
    return found
