# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Build a deterministic Bengali/English token index from catalog metadata."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any

from bangladesh_data.core.snapshots import write_snapshot


def _tokens(value: str) -> set[str]:
    """Split Unicode words while retaining Bengali combining marks."""
    normalized = unicodedata.normalize("NFC", value).casefold()
    tokens: set[str] = set()
    current: list[str] = []
    for character in normalized:
        category = unicodedata.category(character)
        if category[0] in {"L", "N"} or (category[0] == "M" and current):
            current.append(character)
        else:
            if current:
                tokens.add("".join(current))
                current.clear()
    if current:
        tokens.add("".join(current))
    return tokens


def build_search_index(
    catalog_path: str | Path, destination: str | Path
) -> dict[str, Any]:
    document = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
    entries = document.get("datasets") if isinstance(document, dict) else None
    if not isinstance(entries, list):
        raise ValueError("Catalog must contain a datasets array")
    index: dict[str, set[str]] = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            raise ValueError("Each catalog entry must contain a string id")
        values = [entry["id"], str(entry.get("domain", ""))]
        for field in ("name", "description"):
            localized = entry.get(field)
            if isinstance(localized, dict):
                values.extend(
                    str(value) for value in localized.values() if isinstance(value, str)
                )
        for token in set().union(*(_tokens(value) for value in values)):
            index.setdefault(token, set()).add(entry["id"])
    output = {
        "index_version": "1.0.0",
        "documents": len(entries),
        "terms": {token: sorted(ids) for token, ids in sorted(index.items())},
    }
    write_snapshot(output, destination)
    return output
