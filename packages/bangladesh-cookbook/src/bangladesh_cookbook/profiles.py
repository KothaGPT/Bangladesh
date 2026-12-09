# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Reusable dataset quality profiles for cookbook runs."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any, Callable

from bangladesh_schema.validation import validate_document

from .normalize import contains_bengali

Issue = dict[str, str]
ProfileFn = Callable[..., list[Issue]]


def _issue(level: str, message: str) -> Issue:
    return {"level": level, "message": message}


def generic(
    records: list[dict[str, Any]],
    parameters: dict[str, Any],
    context: dict[str, Any],
) -> list[Issue]:
    """Baseline checks: unique ids, NFC text, optional Bengali names."""
    issues: list[Issue] = []
    seen: dict[str, int] = {}
    require_bn = parameters.get("language", "both") in {"bn", "both"}
    for index, record in enumerate(records):
        record_id = record.get("id")
        if not isinstance(record_id, str) or not record_id:
            issues.append(_issue("error", f"record[{index}]: missing non-empty id"))
        elif record_id in seen:
            issues.append(
                _issue(
                    "error",
                    f"record[{index}]: duplicate id {record_id!r} "
                    f"(first seen at record[{seen[record_id]}])",
                )
            )
        else:
            seen[record_id] = index
        for field in ("name_en", "name_bn"):
            value = record.get(field)
            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    issues.append(
                        _issue(
                            "error", f"record[{index}].{field}: must be non-empty text"
                        )
                    )
                elif unicodedata.normalize("NFC", value) != value:
                    issues.append(
                        _issue(
                            "warning",
                            f"record[{index}].{field}: not Unicode NFC normalized",
                        )
                    )
        if require_bn:
            name_bn = record.get("name_bn")
            if name_bn is not None and not contains_bengali(name_bn):
                issues.append(
                    _issue(
                        "warning",
                        f"record[{index}].name_bn: does not contain Bengali script",
                    )
                )
    return issues


def _load_parent_ids(context: dict[str, Any]) -> set[str]:
    """Load parent record ids from a sibling published dataset."""
    parent = context.get("parent_dataset")
    if not parent:
        return set()
    dataset_root = Path(str(context.get("dataset_root", "datasets")))
    records_path = dataset_root / str(parent) / "records.json"
    if not records_path.is_file():
        return set()
    try:
        rows = json.loads(records_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    return {
        row["id"]
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    }


def administrative_geography(
    records: list[dict[str, Any]],
    parameters: dict[str, Any],
    context: dict[str, Any],
) -> list[Issue]:
    """Check admin hierarchy: types, parent references, and cycles."""
    issues = generic(records, parameters, context)
    expected_type = context.get("record_type")
    parent_ids = _load_parent_ids(context)
    by_id = {r["id"]: r for r in records if isinstance(r.get("id"), str)}
    parent_of: dict[str, str] = {}
    for index, record in enumerate(records):
        record_id = record.get("id")
        if not isinstance(record_id, str):
            continue
        if expected_type and record.get("type") != expected_type:
            issues.append(
                _issue(
                    "error",
                    f"record[{index}] {record_id!r}: type must be {expected_type!r}",
                )
            )
        parent_id = record.get("parent_id")
        if parent_id is None:
            continue
        if not isinstance(parent_id, str) or not parent_id.strip():
            issues.append(
                _issue(
                    "error",
                    f"record[{index}] {record_id!r}: parent_id must be a non-empty string",
                )
            )
            continue
        if parent_ids and parent_id not in parent_ids:
            issues.append(
                _issue(
                    "error",
                    f"record[{index}] {record_id!r}: unknown parent_id {parent_id!r}",
                )
            )
        elif not parent_ids and parent_id not in by_id:
            issues.append(
                _issue(
                    "warning",
                    f"record[{index}] {record_id!r}: parent_id {parent_id!r} "
                    "not found in dataset or published parent dataset",
                )
            )
        # Only track edges that can refer to records in this dataset. When a
        # parent dataset is configured, parent_id lives in an external
        # namespace that may legitimately share slugs with local ids.
        if not context.get("parent_dataset") and parent_id in by_id:
            parent_of[record_id] = parent_id
    if context.get("parent_dataset"):
        return issues
    state: dict[str, int] = {}

    def visit(node: str, stack: list[str]) -> None:
        marker = state.get(node, 0)
        if marker == 2:
            return
        if marker == 1:
            start = stack.index(node) if node in stack else 0
            issues.append(
                _issue(
                    "error",
                    "hierarchy cycle: " + " -> ".join(stack[start:] + [node]),
                )
            )
            return
        state[node] = 1
        parent = parent_of.get(node)
        if parent is not None and parent in by_id:
            visit(parent, stack + [node])
        state[node] = 2

    for record_id in sorted(by_id):
        visit(record_id, [])
    return issues


PROFILES: dict[str, ProfileFn] = {
    "generic": generic,
    "administrative_geography": administrative_geography,
}


def record_schema_issues(
    records: list[dict[str, Any]], schema: dict[str, Any] | None
) -> list[Issue]:
    """Validate each record against an optional JSON Schema."""
    if schema is None:
        return []
    issues: list[Issue] = []
    for index, record in enumerate(records):
        result = validate_document(record, schema)
        for issue in result.issues[:20]:
            issues.append(
                _issue("error", f"record[{index}]{issue.path}: {issue.message}")
            )
    return issues
