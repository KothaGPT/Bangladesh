# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""JSON Schema validation with stable, serializable error details."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from jsonschema import Draft202012Validator, FormatChecker


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    path: str
    message: str
    validator: str | None = None


@dataclass(frozen=True, slots=True)
class ValidationResult:
    valid: bool
    issues: tuple[ValidationIssue, ...] = ()

    @property
    def errors(self) -> tuple[str, ...]:
        return tuple(f"{issue.path}: {issue.message}" for issue in self.issues)


def _path(parts: Iterable[Any]) -> str:
    values = [str(part).replace("~", "~0").replace("/", "~1") for part in parts]
    return "/" + "/".join(values) if values else "/"


def validate_schema(schema: dict[str, Any]) -> None:
    """Validate schema syntax and prohibit remote reference resolution.

    The validator is used on repository-contributed schemas. External JSON
    Schema references could cause unexpected network access during validation,
    so only local fragment references are accepted.
    """
    if not isinstance(schema, dict):
        raise TypeError("schema must be a JSON object")

    def inspect(value: Any, location: str = "#") -> None:
        if isinstance(value, dict):
            for key, nested in value.items():
                if key in {"$ref", "$dynamicRef", "$recursiveRef"}:
                    if not isinstance(nested, str) or not nested.startswith("#"):
                        raise ValueError(
                            f"external JSON Schema references are not allowed: {key}={nested!r} at {location}"
                        )
                inspect(nested, f"{location}/{key}")
        elif isinstance(value, list):
            for index, nested in enumerate(value):
                inspect(nested, f"{location}/{index}")

    inspect(schema)
    Draft202012Validator.check_schema(schema)


def validate_document(
    document: Any,
    schema: dict[str, Any],
    *,
    formats: bool = True,
) -> ValidationResult:
    """Validate JSON-compatible ``document`` against Draft 2020-12 schema."""
    validate_schema(schema)
    checker = FormatChecker() if formats else None
    validator = Draft202012Validator(schema, format_checker=checker)
    errors = sorted(
        validator.iter_errors(document),
        key=lambda error: (_path(error.absolute_path), error.message),
    )
    issues = tuple(
        ValidationIssue(_path(error.absolute_path), error.message, error.validator)
        for error in errors
    )
    return ValidationResult(not issues, issues)
