# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Template transform: map source rows to canonical dataset records."""

from __future__ import annotations

from typing import Any

from bangladesh_cookbook.normalize import normalize_text, slugify


def build_dataset(
    records: list[dict[str, Any]], parameters: dict[str, Any]
) -> list[dict[str, Any]]:
    """Return canonical records for this dataset.

    ``records`` is the parsed source payload (list of mappings for tabular
    sources). ``parameters`` contains recipe defaults merged with CLI or
    notebook overrides.
    """
    language = parameters.get("language", "both")
    remove_duplicates = parameters.get("remove_duplicates", True)
    output: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in records:
        record_id = slugify(normalize_text(str(row.get("id", ""))))
        if remove_duplicates and record_id in seen:
            continue
        seen.add(record_id)
        record: dict[str, Any] = {
            "id": record_id,
            "name_en": normalize_text(str(row.get("name_en", ""))),
        }
        if language in {"bn", "both"}:
            name_bn = normalize_text(str(row.get("name_bn", "")))
            if name_bn:
                record["name_bn"] = name_bn
        output.append(record)
    return output
