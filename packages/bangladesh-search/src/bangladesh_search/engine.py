# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from collections.abc import Iterable, Sequence
from typing import Any
from .tokenizer import normalize_query


def _values(record: dict[str, Any], fields: Sequence[str]) -> list[str]:
    values: list[str] = []
    for field in fields:
        current: Any = record
        for part in field.split("."):
            if isinstance(current, dict):
                current = current.get(part)
            else:
                current = None
                break
        if current is None:
            continue
        if isinstance(current, (str, int, float)):
            values.append(str(current))
    # Localized names are a standard nested field in dataset metadata.
    name = record.get("name")
    if isinstance(name, dict):
        values.extend(str(v) for v in name.values() if isinstance(v, (str, int, float)))
    return values


def search_records(
    records: Iterable[dict[str, Any]],
    query: str,
    *,
    fields: Sequence[str] = ("id", "name", "name_bn", "name_en"),
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Return matching records in source order using NFC and casefold matching."""
    needle = normalize_query(query)
    if not needle:
        return []
    if limit is not None and limit < 0:
        raise ValueError("limit must be non-negative")
    if limit == 0:
        return []
    result = []
    for record in records:
        if any(needle in normalize_query(value) for value in _values(record, fields)):
            result.append(record)
            if limit is not None and len(result) >= limit:
                break
    return result
