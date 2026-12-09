# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Tests for the cookbook recipe engine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bangladesh_cookbook import (
    CookbookRunError,
    PromotionError,
    discover_recipes,
    find_recipe,
    load_recipe,
    promote_dataset,
    run_recipe,
    validate_recipe,
)
from bangladesh_cookbook.normalize import contains_bengali, normalize_text, slugify
from bangladesh_cookbook.notebook import notebook_available

REPO_ROOT = Path(__file__).resolve().parents[3]
COOKBOOKS = REPO_ROOT / "cookbooks"
DATASETS = REPO_ROOT / "datasets"


def test_discover_recipes_finds_pilots() -> None:
    recipes = discover_recipes(COOKBOOKS)
    ids = {recipe.id for recipe in recipes}
    assert {
        "bd.geography.divisions",
        "bd.geography.districts",
        "bd.geography.upazilas",
        "bd.geography.unions",
    } <= ids


def test_validate_pilot_recipes() -> None:
    for recipe_id in (
        "bd.geography.divisions",
        "bd.geography.districts",
        "bd.geography.upazilas",
        "bd.geography.unions",
    ):
        recipe = find_recipe(COOKBOOKS, recipe_id)
        assert validate_recipe(recipe) == []


def test_find_recipe_missing() -> None:
    with pytest.raises(Exception, match="Unknown cookbook recipe"):
        find_recipe(COOKBOOKS, "bd.geography.nope")


def test_resolve_parameters_rejects_unknown() -> None:
    recipe = find_recipe(COOKBOOKS, "bd.geography.divisions")
    with pytest.raises(Exception, match="Unknown recipe parameter"):
        from bangladesh_cookbook.recipe import resolve_parameters

        resolve_parameters(recipe, {"bogus": 1})


def test_normalize_helpers() -> None:
    assert normalize_text("  ঢাকা  ") == "ঢাকা"
    assert slugify("New York!") == "new-york"
    assert contains_bengali("বাংলা")
    assert not contains_bengali("Bangla")


def test_run_divisions_is_deterministic(tmp_path: Path) -> None:
    recipe = find_recipe(COOKBOOKS, "bd.geography.divisions")
    result = run_recipe(
        recipe,
        repo_root=tmp_path,
        datasets_root=DATASETS,
        offline=True,
    )
    assert result.passed, result.errors
    assert result.records == 8
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    assert manifest["dataset_id"] == "bd.geography.divisions"
    assert manifest["validation"]["passed"] is True
    assert manifest["output"]["sha256"]
    first_sha = manifest["output"]["sha256"]

    second = run_recipe(
        recipe,
        repo_root=tmp_path,
        datasets_root=DATASETS,
        offline=True,
    )
    second_manifest = json.loads(second.manifest_path.read_text(encoding="utf-8"))
    assert second_manifest["output"]["sha256"] == first_sha

    records = json.loads(result.records_path.read_text(encoding="utf-8"))
    assert records[0]["type"] == "division"
    assert {r["id"] for r in records} >= {"dhaka", "chattogram"}


def test_run_districts_validates_parent_ids(tmp_path: Path) -> None:
    recipe = find_recipe(COOKBOOKS, "bd.geography.districts")
    result = run_recipe(
        recipe, repo_root=tmp_path, datasets_root=DATASETS, offline=True
    )
    assert result.passed, result.errors
    records = json.loads(result.records_path.read_text(encoding="utf-8"))
    division_ids = {
        r["id"]
        for r in json.loads(
            (DATASETS / "geography" / "divisions" / "records.json").read_text(
                encoding="utf-8"
            )
        )
    }
    parents = {r.get("parent_id") for r in records if r.get("parent_id")}
    assert parents <= division_ids


def test_promote_dataset(tmp_path: Path) -> None:
    recipe = find_recipe(COOKBOOKS, "bd.geography.divisions")
    run = run_recipe(recipe, repo_root=tmp_path, datasets_root=DATASETS, offline=True)
    target = promote_dataset(run.dataset_dir, tmp_path / "published")
    assert target == tmp_path / "published" / "geography" / "divisions"
    assert (target / "dataset.json").is_file()
    assert (target / "records.json").is_file()
    assert (target / "schemas" / "record.schema.json").is_file()
    with pytest.raises(PromotionError, match="already exists"):
        promote_dataset(run.dataset_dir, tmp_path / "published")


def test_promote_refuses_failed_run(tmp_path: Path) -> None:
    recipe = find_recipe(COOKBOOKS, "bd.geography.divisions")
    run = run_recipe(recipe, repo_root=tmp_path, datasets_root=DATASETS, offline=True)
    manifest_path = run.manifest_path
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["validation"]["passed"] = False
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(PromotionError, match="validation errors"):
        promote_dataset(run.dataset_dir, tmp_path / "published")


def test_offline_blocks_download(tmp_path: Path, monkeypatch) -> None:
    recipe_dir = tmp_path / "cookbooks" / "demo" / "x"
    recipe_dir.mkdir(parents=True)
    (recipe_dir / "recipe.yaml").write_text(
        """
api_version: cookbook/v1
id: bd.demo.x
version: 0.1.0
dataset:
  id: bd.demo.x
  name: {en: X}
  domain: demo
source:
  id: bbs
  access: download
  url: https://example.com/data.csv
transform:
  module: transform.py
  entrypoint: build_dataset
output:
  directory: build/cookbooks/bd.demo.x
  format: json
  filename: records.json
""",
        encoding="utf-8",
    )
    (recipe_dir / "transform.py").write_text(
        "def build_dataset(records, parameters):\n    return records\n",
        encoding="utf-8",
    )
    recipe = load_recipe(recipe_dir)
    (tmp_path / "cookbooks").mkdir(exist_ok=True)
    with pytest.raises(CookbookRunError, match="--offline"):
        run_recipe(recipe, repo_root=tmp_path, offline=True)


def test_notebook_execution(tmp_path: Path) -> None:
    if not notebook_available():
        pytest.skip("nbclient/ipykernel not installed")
    from bangladesh_cookbook import execute_notebook

    recipe = find_recipe(COOKBOOKS, "bd.geography.divisions")
    path = execute_notebook(recipe.notebook, cwd=recipe.directory, timeout=300)
    assert path.is_file()
