# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Small built-in search adapter so the SDK has no search-package dependency."""

from __future__ import annotations
import unicodedata
from typing import Any, Iterable, Sequence


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold().strip()


def search_records(
    records: Iterable[dict[str, Any]],
    query: str,
    *,
    fields: Sequence[str] = ("id", "name", "name_bn", "name_en"),
    limit: int | None = None,
) -> list[dict[str, Any]]:
    needle = _normalize(query)
    if not needle:
        return []
    if limit is not None and limit < 0:
        raise ValueError("limit must be non-negative")
    if limit == 0:
        return []
    result = []
    for record in records:
        values = []
        for field in fields:
            value: Any = record
            for part in field.split("."):
                value = value.get(part) if isinstance(value, dict) else None
            if isinstance(value, (str, int, float)):
                values.append(str(value))
        name = record.get("name")
        if isinstance(name, dict):
            values.extend(
                str(v) for v in name.values() if isinstance(v, (str, int, float))
            )
        if any(needle in _normalize(value) for value in values):
            result.append(record)
            if limit is not None and len(result) >= limit:
                break
    return result
