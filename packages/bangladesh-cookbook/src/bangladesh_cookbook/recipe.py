# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Cookbook recipe loading and validation."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, SchemaError

RECIPE_FILENAME = "recipe.yaml"
SCHEMA_RELPATH = Path("cookbooks") / "schemas" / "recipe.schema.json"
MAX_RECIPE_BYTES = 1_048_576


class RecipeError(ValueError):
    """Raised when a cookbook recipe is missing or invalid."""


def find_repo_root(start: str | Path) -> Path | None:
    """Locate the repository root by searching for ``cookbooks/`` upwards."""
    current = Path(start).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if (candidate / "cookbooks").is_dir():
            return candidate
    return None


def recipe_schema_path(start: str | Path = ".") -> Path | None:
    """Return the canonical recipe JSON Schema path, if discoverable."""
    override = os.environ.get("BANGLADESH_RECIPE_SCHEMA")
    if override:
        path = Path(override)
        return path if path.is_file() else None
    root = find_repo_root(start)
    if root is None:
        return None
    path = root / SCHEMA_RELPATH
    return path if path.is_file() else None


def _safe_load_yaml(raw: bytes, source: Path) -> Any:
    class UniqueKeyLoader(yaml.SafeLoader):
        pass

    def construct_mapping(loader: Any, node: Any, deep: bool = False) -> dict[Any, Any]:
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in mapping:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"found duplicate key {key!r}",
                    key_node.start_mark,
                )
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping

    UniqueKeyLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping
    )
    try:
        return yaml.load(raw.decode("utf-8"), Loader=UniqueKeyLoader)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise RecipeError(f"Cannot parse recipe {source}: {exc}") from exc


@dataclass(frozen=True, slots=True)
class Recipe:
    """A validated cookbook recipe and its on-disk location."""

    directory: Path
    document: dict[str, Any]

    @property
    def id(self) -> str:
        return str(self.document["id"])

    @property
    def dataset_id(self) -> str:
        return str(self.document["dataset"]["id"])

    @property
    def version(self) -> str:
        return str(self.document["version"])

    @property
    def domain(self) -> str:
        return str(self.document["dataset"]["domain"])

    @property
    def parameters(self) -> dict[str, Any]:
        params = self.document.get("parameters") or {}
        return {
            name: spec.get("default")
            for name, spec in params.items()
            if isinstance(spec, dict)
        }

    @property
    def parameter_specs(self) -> dict[str, Any]:
        params = self.document.get("parameters") or {}
        return {name: spec for name, spec in params.items() if isinstance(spec, dict)}

    @property
    def notebook(self) -> Path:
        return self.directory / "build.ipynb"

    def file(self, relative: str) -> Path:
        """Resolve a recipe-relative path, rejecting escapes."""
        path = (self.directory / relative).resolve()
        if (
            self.directory.resolve() not in path.parents
            and path != self.directory.resolve()
        ):
            raise RecipeError(f"Path escapes recipe directory: {relative!r}")
        return path


def load_recipe(directory: str | Path) -> Recipe:
    """Load ``recipe.yaml`` from a recipe directory."""
    recipe_dir = Path(directory).resolve()
    recipe_path = recipe_dir / RECIPE_FILENAME
    if not recipe_path.is_file():
        raise RecipeError(f"Missing {RECIPE_FILENAME}: {recipe_path}")
    with recipe_path.open("rb") as stream:
        raw = stream.read(MAX_RECIPE_BYTES + 1)
    if len(raw) > MAX_RECIPE_BYTES:
        raise RecipeError(f"Recipe exceeds size limit: {recipe_path}")
    document = _safe_load_yaml(raw, recipe_path)
    if not isinstance(document, dict):
        raise RecipeError(f"Recipe must be a YAML mapping: {recipe_path}")
    return Recipe(directory=recipe_dir, document=document)


def validate_recipe(recipe: Recipe) -> list[str]:
    """Return structural and JSON-Schema validation errors for a recipe."""
    errors: list[str] = []
    document = recipe.document
    if document.get("api_version") != "cookbook/v1":
        errors.append("api_version must be 'cookbook/v1'")
    dataset = document.get("dataset")
    if not isinstance(dataset, dict):
        errors.append("dataset must be an object")
    else:
        if dataset.get("id") != document.get("id"):
            errors.append("dataset.id must equal the recipe id")
        domain = dataset.get("domain")
        if isinstance(domain, str) and recipe_dir_domain(recipe) != domain:
            errors.append(
                f"dataset.domain {domain!r} does not match recipe path domain "
                f"{recipe_dir_domain(recipe)!r}"
            )
    source = document.get("source")
    if isinstance(source, dict):
        access = source.get("access")
        if access == "fixture":
            fixture = source.get("fixture")
            if not source.get("fixture"):
                errors.append("source.fixture is required when access is 'fixture'")
            elif isinstance(fixture, str) and not recipe.file(fixture).is_file():
                errors.append(f"source fixture not found: {fixture}")
        if access == "download" and not source.get("url"):
            errors.append("source.url is required when access is 'download'")
        if access == "manual" and source.get("fixture"):
            errors.append("source.fixture is only valid for access 'fixture'")
    transform = document.get("transform")
    if isinstance(transform, dict):
        module = transform.get("module")
        if isinstance(module, str):
            module_path = recipe.file(module)
            if not module_path.is_file():
                errors.append(f"transform module not found: {module}")
    validation = document.get("validation")
    if isinstance(validation, dict):
        schema_ref = validation.get("record_schema")
        if isinstance(schema_ref, str) and not recipe.file(schema_ref).is_file():
            errors.append(f"record schema not found: {schema_ref}")
    schema_path = recipe_schema_path(recipe.directory)
    if schema_path is not None:
        try:
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
        except (OSError, json.JSONDecodeError, SchemaError) as exc:
            errors.append(f"recipe schema is invalid: {exc}")
        else:
            validator = Draft202012Validator(schema)
            for issue in sorted(
                validator.iter_errors(document), key=lambda e: e.message
            ):
                location = "/" + "/".join(str(p) for p in issue.absolute_path)
                errors.append(f"{location}: {issue.message}")
    return errors


def recipe_dir_domain(recipe: Recipe) -> str:
    """Return the cookbook category directory (e.g. ``geography``)."""
    root = find_repo_root(recipe.directory)
    if root is not None:
        cookbooks = root / "cookbooks"
        try:
            relative = recipe.directory.relative_to(cookbooks)
        except ValueError:
            pass
        else:
            if relative.parts:
                return relative.parts[0]
    return recipe.directory.parent.name


def resolve_parameters(
    recipe: Recipe, overrides: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Merge user parameter overrides over recipe defaults with validation."""
    resolved = dict(recipe.parameters)
    specs = recipe.parameter_specs
    for key, value in (overrides or {}).items():
        if key not in specs:
            raise RecipeError(f"Unknown recipe parameter: {key!r}")
        spec = specs[key]
        choices = spec.get("choices")
        if choices is not None and value not in choices:
            raise RecipeError(
                f"Parameter {key!r} must be one of {choices!r}, got {value!r}"
            )
        resolved[key] = value
    return resolved
