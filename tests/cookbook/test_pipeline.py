# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Integration tests for the cookbook pipeline against repo recipes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bangladesh_cookbook import (
    discover_recipes,
    find_recipe,
    run_recipe,
    validate_recipe,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
COOKBOOKS = REPO_ROOT / "cookbooks"
DATASETS = REPO_ROOT / "datasets"


def test_all_recipes_validate() -> None:
    recipes = discover_recipes(COOKBOOKS)
    assert recipes, "expected at least one cookbook recipe"
    for recipe in recipes:
        errors = validate_recipe(recipe)
        assert errors == [], f"{recipe.id}: {errors}"


@pytest.mark.parametrize(
    "recipe_id,expected_records",
    [
        ("bd.geography.divisions", 8),
        ("bd.geography.districts", 64),
        ("bd.geography.upazilas", 503),
        ("bd.geography.unions", 2564),
        ("bd.environment.rivers", 576),
        ("bd.country.profile", 1),
    ],
)
def test_fixture_recipes_run_offline(
    tmp_path: Path, recipe_id: str, expected_records: int
) -> None:
    recipe = find_recipe(COOKBOOKS, recipe_id)
    result = run_recipe(
        recipe,
        repo_root=tmp_path,
        datasets_root=DATASETS,
        offline=True,
    )
    assert result.passed, result.errors
    assert result.records == expected_records
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    assert manifest["validation"]["passed"] is True
    metadata = json.loads(
        (result.dataset_dir / "dataset.json").read_text(encoding="utf-8")
    )
    assert metadata["id"] == recipe.dataset_id
    assert metadata["license"]["status"] == "pending_review"
