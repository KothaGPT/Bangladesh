# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Transform raw river fixture rows into canonical dataset records."""

from __future__ import annotations

from typing import Any

from bangladesh_cookbook.normalize import normalize_text, slugify


def _field(row: dict[str, Any], name: str) -> str:
    value = row.get(name)
    if value is None:
        return ""
    return normalize_text(str(value))


def build_dataset(
    records: list[dict[str, Any]], parameters: dict[str, Any]
) -> list[dict[str, Any]]:
    """Map fixture columns to canonical river records."""
    language = parameters.get("language", "both")
    remove_duplicates = parameters.get("remove_duplicates", True)
    output: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in records:
        record_id = slugify(_field(row, "river_code"))
        if remove_duplicates and record_id in seen:
            continue
        seen.add(record_id)
        record: dict[str, Any] = {
            "id": record_id,
            "type": "river",
            "name_en": _field(row, "en_name"),
        }
        if language in {"bn", "both"}:
            name_bn = _field(row, "bn_name")
            if name_bn:
                record["name_bn"] = name_bn
        qid = _field(row, "wikidata_id")
        if qid:
            record["qid"] = qid
        output.append(record)
    return output
