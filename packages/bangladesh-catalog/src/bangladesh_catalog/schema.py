# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Dataset contract access through the shared schema distribution."""

from __future__ import annotations

from typing import Any

from bangladesh_schema import get_schema, validate_document as validate_schema_document


def dataset_schema() -> dict[str, Any]:
    """Return the canonical dataset metadata schema."""
    return get_schema("dataset")


def validate_document(
    document: Any, schema: dict[str, Any] | None = None
) -> list[tuple[str, str]]:
    """Return stable (JSON pointer, message) pairs for catalog validation."""
    result = validate_schema_document(document, schema or dataset_schema())
    return [(issue.path, issue.message) for issue in result.issues]
