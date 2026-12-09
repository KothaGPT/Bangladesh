# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Transform the raw country profile fixture into a canonical record."""

from __future__ import annotations

from typing import Any

from bangladesh_cookbook.normalize import normalize_text, slugify


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = normalize_text(str(value))
    return text or None


def build_dataset(
    records: list[dict[str, Any]], parameters: dict[str, Any]
) -> list[dict[str, Any]]:
    """Map the single-row country fixture to the canonical profile record."""
    language = parameters.get("language", "both")
    include_bn = language in {"bn", "both"}
    if len(records) != 1:
        raise ValueError("country profile fixture must contain exactly one row")
    row = records[0]
    record: dict[str, Any] = {
        "id": slugify(_text(row.get("en_name")) or "bangladesh"),
        "type": "country",
        "name_en": _text(row.get("en_name")) or "",
        "official_name_en": _text(row.get("official_en")),
        "capital": _text(row.get("capital_en")),
        "iso_a2": _text(row.get("iso_a2")),
        "iso_a3": _text(row.get("iso_a3")),
        "iso_numeric": _text(row.get("iso_numeric")),
        "calling_code": _text(row.get("calling_code")),
        "currency_code": _text(row.get("currency_code")),
        "currency_name_en": _text(row.get("currency_en")),
        "region": _text(row.get("region")),
        "subregion": _text(row.get("subregion")),
        "divisions": row.get("divisions"),
        "timezones": row.get("timezones") or [],
    }
    if include_bn:
        for source_key, target_key in (
            ("bn_name", "name_bn"),
            ("official_bn", "official_name_bn"),
            ("capital_bn", "capital_bn"),
            ("currency_bn", "currency_name_bn"),
        ):
            value = _text(row.get(source_key))
            if value:
                record[target_key] = value
    languages = row.get("languages")
    if isinstance(languages, list):
        normalized_languages = []
        for lang in languages:
            if not isinstance(lang, dict):
                continue
            item: dict[str, Any] = {
                "code": _text(lang.get("code")),
                "name_en": _text(lang.get("name_en")),
                "official": bool(lang.get("official")),
            }
            if include_bn:
                name_bn = _text(lang.get("name_bn"))
                if name_bn:
                    item["name_bn"] = name_bn
            normalized_languages.append(
                {k: v for k, v in item.items() if v is not None}
            )
        record["languages"] = normalized_languages
    return [{k: v for k, v in record.items() if v is not None}]
