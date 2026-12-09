# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Transform postal-code fixture rows into canonical dataset records."""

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
    """Map fixture columns to canonical postal code records."""
    language = parameters.get("language", "both")
    remove_duplicates = parameters.get("remove_duplicates", True)
    output: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in records:
        place = _field(row, "en_name")
        postal_code = _field(row, "postal_code")
        if not place or not postal_code:
            continue
        record_id = slugify(f"{place}-{postal_code}")
        if remove_duplicates and record_id in seen:
            continue
        seen.add(record_id)
        record: dict[str, Any] = {
            "id": record_id,
            "type": "postal_code",
            "name_en": place,
            "code": postal_code,
        }
        if language in {"bn", "both"}:
            name_bn = _field(row, "bn_name")
            if name_bn:
                record["name_bn"] = name_bn
        qid = _field(row, "wikidata_id")
        if qid:
            record["qid"] = qid
        place_type = _field(row, "place_type")
        if place_type:
            record["place_type"] = place_type
        output.append(record)
    return output
