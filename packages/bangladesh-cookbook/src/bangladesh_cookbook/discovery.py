# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Discover cookbook recipes under a ``cookbooks/`` directory."""

from __future__ import annotations

from pathlib import Path

from .recipe import RECIPE_FILENAME, Recipe, RecipeError, load_recipe

_TEMPLATE_DIRNAME = "_template"


def discover_recipes(root: str | Path) -> list[Recipe]:
    """Load every ``recipe.yaml`` below ``root``, skipping ``_template``."""
    base = Path(root).resolve()
    if not base.is_dir():
        raise RecipeError(f"Cookbooks directory not found: {base}")
    recipes: list[Recipe] = []
    for recipe_path in sorted(base.rglob(RECIPE_FILENAME)):
        directory = recipe_path.parent
        if _TEMPLATE_DIRNAME in directory.relative_to(base).parts:
            continue
        recipes.append(load_recipe(directory))
    return recipes


def find_recipe(root: str | Path, recipe_id: str) -> Recipe:
    """Find a recipe by its ``id`` field."""
    for recipe in discover_recipes(root):
        if recipe.id == recipe_id:
            return recipe
    raise RecipeError(f"Unknown cookbook recipe: {recipe_id}")
