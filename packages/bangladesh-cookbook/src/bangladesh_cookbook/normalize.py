# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Shared normalization helpers for cookbook transformations.

These helpers never translate or transliterate; they only normalize
encoding, whitespace, and identifier shape. Values derived from a source
must remain distinguishable from source-provided values.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

_BENGALI_RANGE = re.compile(r"[ঀ-৿]")
_SLUG_STRIP = re.compile(r"[^a-z0-9]+")


def normalize_text(value: str) -> str:
    """NFC-normalize text and collapse internal whitespace."""
    if not isinstance(value, str):
        raise TypeError("value must be str")
    normalized = unicodedata.normalize("NFC", value)
    return " ".join(normalized.split())


def normalize_optional(value: Any) -> str | None:
    """Normalize a possibly-missing string field to ``None`` or text."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError("value must be str or None")
    normalized = normalize_text(value)
    return normalized or None


def contains_bengali(value: str) -> bool:
    """Return True when ``value`` contains at least one Bengali code point."""
    return bool(_BENGALI_RANGE.search(value))


def slugify(value: str) -> str:
    """Convert text to a stable lowercase ASCII identifier slug."""
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    slug = _SLUG_STRIP.sub("-", normalized.lower()).strip("-")
    if not slug:
        raise ValueError(f"cannot derive a slug from {value!r}")
    return slug


def clean_record(record: dict[str, Any]) -> dict[str, Any]:
    """Drop ``None`` values recursively one level for stable output."""
    return {key: value for key, value in record.items() if value is not None}
