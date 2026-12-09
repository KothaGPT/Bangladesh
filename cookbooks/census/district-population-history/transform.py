# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Transform population fixture rows into canonical dataset records."""

from __future__ import annotations

from typing import Any

from bangladesh_cookbook.normalize import normalize_text, slugify

DATASET_TYPE = "district_population"
ID_COL = "district"
EXTRA_COL = "district"


def _field(row: dict[str, Any], name: str) -> str:
    value = row.get(name)
    if value is None:
        return ""
    return normalize_text(str(value))


def build_dataset(
    records: list[dict[str, Any]], parameters: dict[str, Any]
) -> list[dict[str, Any]]:
    """Map fixture columns to canonical population records."""
    language = parameters.get("language", "both")
    remove_duplicates = parameters.get("remove_duplicates", True)
    output: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in records:
        slug = slugify(_field(row, ID_COL))
        year = _field(row, "year")
        record_id = f"{slug}-{year}" if year else slug
        if not slug or slug == "-":
            continue
        if remove_duplicates and record_id in seen:
            continue
        seen.add(record_id)
        population = _field(row, "population")
        record: dict[str, Any] = {
            "id": record_id,
            "type": DATASET_TYPE,
            "name_en": _field(row, "en_name"),
            "population": int(population) if population.isdigit() else population,
        }
        extra = _field(row, EXTRA_COL)
        if extra:
            record[EXTRA_COL] = extra
        year = _field(row, "year")
        if year:
            record["year"] = int(year) if year.isdigit() else year
        if language in {"bn", "both"}:
            name_bn = _field(row, "bn_name")
            if name_bn:
                record["name_bn"] = name_bn
        qid = _field(row, "wikidata_id")
        if qid:
            record["qid"] = qid
        output.append(record)
    return output
