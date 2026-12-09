# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Package schema discovery without relying on the current working directory."""

from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from importlib.resources import files
import json
from typing import Any, cast

from .validation import validate_schema

SCHEMA_NAMES = {
    "dataset": "dataset.schema.json",
    "record": "record.schema.json",
    "provenance": "provenance.schema.json",
}


@lru_cache(maxsize=32)
def _load_schema(name: str) -> dict[str, Any]:
    try:
        filename = SCHEMA_NAMES[name]
    except KeyError as exc:
        raise KeyError(
            f"Unknown schema {name!r}; available: {', '.join(sorted(SCHEMA_NAMES))}"
        ) from exc
    resource = files("bangladesh_schema").joinpath("schemas").joinpath(filename)
    schema = cast(dict[str, Any], json.loads(resource.read_text(encoding="utf-8")))
    validate_schema(schema)
    return schema


def get_schema(name: str) -> dict[str, Any]:
    """Return an independent copy of a bundled schema by short name."""
    return deepcopy(_load_schema(name))


class SchemaRegistry:
    """Mutable per-instance registry for custom or overridden schemas."""

    def __init__(self) -> None:
        self._schemas: dict[str, dict[str, Any]] = {}

    def register(
        self, name: str, schema: dict[str, Any], *, replace: bool = False
    ) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Schema name must not be empty")
        if name in self._schemas and not replace:
            raise ValueError(f"Schema {name!r} is already registered")
        validate_schema(schema)
        self._schemas[name] = deepcopy(schema)

    def get(self, name: str) -> dict[str, Any]:
        if name in self._schemas:
            return deepcopy(self._schemas[name])
        return get_schema(name)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(set(SCHEMA_NAMES) | set(self._schemas)))
