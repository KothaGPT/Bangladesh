# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Duplicate record identifier checks."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from typing import Any


def find_duplicate_ids(
    records: Iterable[Mapping[str, Any]], *, id_field: str = "id"
) -> dict[str, list[int]]:
    positions: dict[str, list[int]] = defaultdict(list)
    for index, record in enumerate(records):
        value = record.get(id_field)
        if isinstance(value, str) and value:
            positions[value].append(index)
    return {
        value: indexes
        for value, indexes in sorted(positions.items())
        if len(indexes) > 1
    }
