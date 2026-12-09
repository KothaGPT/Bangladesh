# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import pytest
from bangladesh_schema import SchemaRegistry, get_schema, validate_document


def test_valid_record_schema():
    result = validate_document(
        {"id": "BD-1", "name": {"en": "Dhaka", "bn": "ঢাকা"}}, get_schema("record")
    )
    assert result.valid


def test_invalid_record_returns_path():
    result = validate_document({"name": {}}, get_schema("record"))
    assert not result.valid
    assert result.issues[0].path == "/"


def test_registry_prevents_accidental_overwrite():
    registry = SchemaRegistry()
    registry.register("custom", {"type": "string"})
    with pytest.raises(ValueError):
        registry.register("custom", {"type": "number"})


def test_schema_registry_returns_defensive_copy():
    registry = SchemaRegistry()
    schema = registry.get("dataset")
    schema["title"] = "mutated"
    assert registry.get("dataset")["title"] != "mutated"


def test_schema_validation_rejects_remote_references():
    with pytest.raises(ValueError, match="external JSON Schema references"):
        validate_document({}, {"$ref": "https://example.invalid/schema.json"})


def test_schema_registry_validates_before_registering():
    registry = SchemaRegistry()
    with pytest.raises(ValueError, match="external JSON Schema references"):
        registry.register("unsafe", {"$ref": "https://example.invalid/schema.json"})
    assert "unsafe" not in registry.names()
