# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Administrative parent-reference and cycle validation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def validate_hierarchy(
    records: Iterable[Mapping[str, Any]], *, root_ids: set[str] | None = None
) -> list[str]:
    rows = list(records)
    errors: list[str] = []
    allowed_roots = root_ids or set()
    by_id: dict[str, Mapping[str, Any]] = {}
    for index, record in enumerate(rows):
        record_id = record.get("id")
        if not isinstance(record_id, str) or not record_id:
            errors.append(f"record[{index}]: missing non-empty id")
            continue
        if record_id in by_id:
            errors.append(f"record[{index}]: duplicate id {record_id!r}")
        else:
            by_id[record_id] = record
    parent_by_id: dict[str, str] = {}
    for record_id, record in by_id.items():
        parent_id = record.get("parent_id")
        if parent_id is None:
            if root_ids is not None and record_id not in allowed_roots:
                errors.append(f"{record_id}: parent_id is required")
            continue
        if not isinstance(parent_id, str) or not parent_id.strip():
            errors.append(f"{record_id}: parent_id must be a non-empty string or null")
            continue
        if parent_id not in by_id and parent_id not in allowed_roots:
            errors.append(f"{record_id}: unknown parent_id {parent_id!r}")
        else:
            parent_by_id[record_id] = parent_id
    state: dict[str, int] = {}

    def visit(node: str, stack: list[str]) -> None:
        marker = state.get(node, 0)
        if marker == 2:
            return
        if marker == 1:
            start = stack.index(node) if node in stack else 0
            cycle = stack[start:] + [node]
            errors.append("hierarchy cycle: " + " -> ".join(cycle))
            return
        state[node] = 1
        parent = parent_by_id.get(node)
        if parent in by_id:
            visit(parent, stack + [node])
        state[node] = 2

    for record_id in sorted(by_id):
        visit(record_id, [])
    return errors
