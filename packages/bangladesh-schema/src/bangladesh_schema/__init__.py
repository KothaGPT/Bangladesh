# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Schema registry and JSON document validation."""

from .registry import SchemaRegistry, get_schema
from .validation import (
    ValidationIssue,
    ValidationResult,
    validate_document,
    validate_schema,
)
from .versions import SCHEMA_VERSION

__all__ = [
    "SCHEMA_VERSION",
    "SchemaRegistry",
    "ValidationIssue",
    "ValidationResult",
    "get_schema",
    "validate_document",
    "validate_schema",
]
