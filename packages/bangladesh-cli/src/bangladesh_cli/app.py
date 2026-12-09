# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from __future__ import annotations
from pathlib import Path
import json
import typer
from rich.console import Console
from rich.table import Table
from bangladesh_data import BangladeshData
from bangladesh_catalog import (
    build_catalog,
    create_dataset_from_file,
    validate_dataset_tree,
    validate_geography_integrity,
)
from bangladesh_search import search_records
from bangladesh_cookbook import (
    CookbookRunError,
    NotebookError,
    PromotionError,
    RecipeError,
    discover_recipes,
    execute_notebook,
    find_recipe,
    load_recipe,
    promote_dataset,
    run_recipe,
    validate_recipe,
)
from bangladesh_data.core.resolver import DatasetId

app = typer.Typer(help="Bangladesh data and developer toolkit", no_args_is_help=True)
data_app = typer.Typer(
    help="Inspect and validate installed datasets", no_args_is_help=True
)
catalog_app = typer.Typer(help="Build dataset catalogs", no_args_is_help=True)
export_app = typer.Typer(help="Export installed datasets", no_args_is_help=True)
app.add_typer(data_app, name="data")
app.add_typer(catalog_app, name="catalog")
app.add_typer(export_app, name="export")
console = Console()


@app.command()
def info() -> None:
    """Display basic Bangladesh package information."""
    country = BangladeshData().country()
    console.print(
        f"[bold]{country.name_en}[/bold] / {country.name_bn} ({country.code})"
    )
    console.print("Offline-first reference data and API SDK")


@data_app.command("list")
def data_list() -> None:
    """List datasets registered in the configured data manifest."""
    entries = BangladeshData().list_datasets()
    if not entries:
        console.print("No datasets are installed.")
        return
    table = Table("Dataset ID", "Version", "Status", "Format")
    for item in entries:
        table.add_row(
            str(item["id"]),
            str(item.get("version", "")),
            str(item.get("status", "")),
            str(item.get("format", "")),
        )
    console.print(table)


@data_app.command("show")
def data_show(dataset_id: str) -> None:
    """Show dataset metadata and provenance."""
    try:
        item = BangladeshData().get_dataset_metadata(dataset_id)
    except KeyError as exc:
        raise typer.BadParameter(f"Unknown dataset {dataset_id}") from exc
    console.print_json(json.dumps(item, ensure_ascii=False))


@data_app.command("import")
def data_import(
    source: Path = typer.Argument(
        ..., exists=True, file_okay=True, dir_okay=False, readable=True
    ),
    dataset_id: str = typer.Option(
        ..., "--id", help="Stable ID, e.g. bd.geography.divisions"
    ),
    name_en: str = typer.Option(..., "--name-en"),
    name_bn: str | None = typer.Option(None, "--name-bn"),
    root: Path = typer.Option(Path("datasets"), "--root"),
    source_name: str | None = typer.Option(None, "--source-name"),
    source_url: str | None = typer.Option(None, "--source-url"),
    source_format: str | None = typer.Option(None, "--source-format"),
) -> None:
    """Import a local file into a new unverified dataset directory."""
    try:
        destination = create_dataset_from_file(
            source,
            root,
            dataset_id=dataset_id,
            name_en=name_en,
            name_bn=name_bn,
            source_name=source_name,
            source_url=source_url,
            source_format=source_format,
        )
    except (ValueError, FileExistsError, OSError, RuntimeError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1) from exc
    console.print(f"[green]Imported unverified dataset:[/green] {destination}")
    console.print(
        "Review source authority and redistribution rights before publishing."
    )


@data_app.command("validate")
def data_validate(
    root: Path = typer.Option(Path("datasets"), help="Dataset root"),
    sources: Path = typer.Option(Path("sources/registry.yaml"), help="Source registry"),
    strict: bool = typer.Option(True, "--strict/--no-strict"),
    max_file_bytes: int = typer.Option(
        536_870_912, min=1, help="Maximum dataset payload size in bytes"
    ),
) -> None:
    """Validate dataset metadata, safe file paths, and declared checksums."""
    errors = validate_dataset_tree(
        root,
        sources_file=sources if sources.is_file() else None,
        max_file_bytes=max_file_bytes,
    )
    warnings = validate_geography_integrity(root, max_file_bytes=max_file_bytes)
    for warning in warnings:
        console.print(f"[yellow]warning:[/yellow] {warning}")
    if errors:
        for error in errors:
            console.print(f"[red]{error}[/red]")
        if strict:
            raise typer.Exit(1)
    else:
        console.print("[green]Dataset validation passed.[/green]")


@catalog_app.command("build")
def catalog_build(
    source: Path = typer.Option(Path("datasets")),
    output: Path = typer.Option(Path("build/catalog")),
    sources: Path = typer.Option(Path("sources/registry.yaml"), help="Source registry"),
    strict: bool = typer.Option(True, "--strict/--no-strict"),
    max_file_bytes: int = typer.Option(
        536_870_912, min=1, help="Maximum dataset payload size in bytes"
    ),
) -> None:
    """Build a reproducible catalog from dataset.json metadata files."""
    try:
        result = build_catalog(
            source,
            output,
            strict=strict,
            sources_file=sources if sources.is_file() else None,
            max_file_bytes=max_file_bytes,
        )
    except ValueError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1) from exc
    console.print(
        f"[green]Built catalog with {result['count']} dataset(s): {output / 'catalog.json'}[/green]"
    )


@app.command()
def search(query: str, limit: int = typer.Option(20, min=1, max=500)) -> None:
    """Search registered dataset metadata in Bengali or English."""
    records = BangladeshData().list_datasets()
    found = search_records(
        records, query, fields=("id", "name_en", "name_bn", "domain"), limit=limit
    )
    for item in found:
        console.print(item["id"])
    if not found:
        console.print("No matching datasets.")


@export_app.command("dataset")
def export_dataset(
    dataset_id: str,
    destination: Path = typer.Option(..., "--to"),
    format: str = typer.Option("json", case_sensitive=False),
) -> None:
    """Export one registered dataset as JSON or CSV."""
    bd = BangladeshData()
    records = bd.get_dataset(dataset_id)
    from bangladesh_data.exporters import export_dataset

    try:
        export_dataset(records, destination, format)
    except (TypeError, ValueError, RuntimeError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    console.print(f"Exported {dataset_id} to {destination}")


api_app = typer.Typer(help="Run the API service")


@api_app.command("serve")
def api_serve(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(8000, min=1, max=65535),
    reload: bool = False,
) -> None:
    """Start the FastAPI application using Uvicorn."""
    import uvicorn

    uvicorn.run("bangladesh_api.app:app", host=host, port=port, reload=reload)


app.add_typer(api_app, name="api")

cookbook_app = typer.Typer(
    help="Generate and validate cookbook datasets", no_args_is_help=True
)
app.add_typer(cookbook_app, name="cookbook")


def _repo_root() -> Path:
    from bangladesh_cookbook.recipe import find_repo_root

    root = find_repo_root(Path.cwd())
    return root if root is not None else Path.cwd()


@cookbook_app.command("list")
def cookbook_list(
    root: Path = typer.Option(Path("cookbooks"), help="Cookbooks directory"),
) -> None:
    """List discovered cookbook recipes."""
    try:
        recipes = discover_recipes(root)
    except RecipeError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1) from exc
    if not recipes:
        console.print("No cookbook recipes found.")
        return
    table = Table("Recipe ID", "Dataset ID", "Version", "Domain", "Source")
    for recipe in recipes:
        source = recipe.document.get("source") or {}
        table.add_row(
            recipe.id,
            recipe.dataset_id,
            recipe.version,
            recipe.domain,
            str(source.get("access", "")),
        )
    console.print(table)


@cookbook_app.command("show")
def cookbook_show(
    recipe_id: str,
    root: Path = typer.Option(Path("cookbooks"), help="Cookbooks directory"),
) -> None:
    """Show recipe metadata and resolved parameters."""
    try:
        recipe = find_recipe(root, recipe_id)
    except RecipeError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1) from exc
    payload = {
        "id": recipe.id,
        "dataset_id": recipe.dataset_id,
        "version": recipe.version,
        "domain": recipe.domain,
        "directory": str(recipe.directory),
        "parameters": recipe.parameters,
        "notebook": str(recipe.notebook),
    }
    console.print_json(json.dumps(payload, ensure_ascii=False, indent=2))


@cookbook_app.command("init")
def cookbook_init(
    dataset_id: str,
    root: Path = typer.Option(Path("cookbooks"), help="Cookbooks directory"),
    force: bool = typer.Option(False, "--force", help="Overwrite existing recipe"),
) -> None:
    """Generate a cookbook recipe from the template."""
    import shutil

    try:
        parsed = DatasetId.parse(dataset_id)
    except (ValueError, TypeError) as exc:
        raise typer.BadParameter(f"Invalid dataset ID: {exc}") from exc
    slug = parsed.resource.split(".")[-1]
    target = root / parsed.domain / slug
    template = root / "_template"
    if not template.is_dir():
        console.print(f"[red]Template not found: {template}[/red]")
        raise typer.Exit(1)
    if target.exists() and not force:
        console.print(f"[red]Recipe already exists: {target}[/red]")
        raise typer.Exit(1)
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for item in template.iterdir():
        if item.name in {"recipe.yaml", "README.md"}:
            continue
        if item.is_dir():
            shutil.copytree(item, target / item.name)
        else:
            shutil.copy2(item, target / item.name)
    recipe_yaml = (template / "recipe.yaml").read_text(encoding="utf-8")
    recipe_yaml = (
        recipe_yaml.replace("bd.domain.dataset", dataset_id)
        .replace("domain: domain", f"domain: {parsed.domain}")
        .replace("Dataset Name", f"{parsed.resource} dataset")
        .replace("ডেটাসেটের নাম", f"{parsed.resource} ডেটাসেট")
        .replace("source-id-from-sources-registry", "manual-source")
    )
    (target / "recipe.yaml").write_text(recipe_yaml, encoding="utf-8")
    readme = (template / "README.md").read_text(encoding="utf-8")
    (target / "README.md").write_text(
        readme.replace("bd.domain.dataset", dataset_id), encoding="utf-8"
    )
    console.print(f"[green]Created recipe:[/green] {target}")
    console.print("Next: edit recipe.yaml, transform.py, and fixtures/.")


@cookbook_app.command("validate")
def cookbook_validate(
    recipe_id: str | None = typer.Argument(None, help="Recipe ID (omit with --all)"),
    all_recipes: bool = typer.Option(False, "--all", help="Validate every recipe"),
    root: Path = typer.Option(Path("cookbooks"), help="Cookbooks directory"),
) -> None:
    """Validate recipe contracts and referenced files."""
    try:
        recipes = (
            discover_recipes(root)
            if all_recipes
            else [find_recipe(root, recipe_id or "")]
        )
    except RecipeError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1) from exc
    if not all_recipes and recipe_id is None:
        console.print("[red]Provide a recipe ID or --all[/red]")
        raise typer.Exit(1)
    failed = False
    for recipe in recipes:
        errors = validate_recipe(recipe)
        if errors:
            failed = True
            for error in errors:
                console.print(f"[red]{recipe.id}: {error}[/red]")
        else:
            console.print(f"[green]{recipe.id}: ok[/green]")
    if failed:
        raise typer.Exit(1)


def _parse_params(pairs: list[str] | None) -> dict:
    import yaml

    params: dict = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise typer.BadParameter(f"--param expects key=value, got {pair!r}")
        key, _, raw = pair.partition("=")
        params[key.strip()] = yaml.safe_load(raw)
    return params


@cookbook_app.command("run")
def cookbook_run(
    recipe_id: str | None = typer.Argument(None, help="Recipe ID (omit with --all)"),
    all_recipes: bool = typer.Option(False, "--all", help="Run every recipe"),
    param: list[str] = typer.Option(None, "--param", help="Override: key=value"),
    source: Path | None = typer.Option(
        None, "--source", help="Manual source file for access: manual"
    ),
    offline: bool = typer.Option(False, "--offline", help="Forbid network access"),
    notebook: bool = typer.Option(
        False, "--notebook", help="Execute build.ipynb instead of the pipeline"
    ),
    root: Path = typer.Option(Path("cookbooks"), help="Cookbooks directory"),
) -> None:
    """Execute a cookbook recipe and stage the generated dataset."""
    if all_recipes == (recipe_id is not None):
        console.print("[red]Provide either a recipe ID or --all, not both[/red]")
        raise typer.Exit(1)
    try:
        recipes = (
            discover_recipes(root)
            if all_recipes
            else [find_recipe(root, recipe_id or "")]
        )
        parameters = _parse_params(param)
        repo_root = _repo_root()
    except (RecipeError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1) from exc
    failed = False
    for recipe in recipes:
        try:
            if notebook:
                timeout = int(
                    (recipe.document.get("execution") or {}).get("timeout_seconds", 600)
                )
                execute_notebook(recipe.notebook, cwd=recipe.directory, timeout=timeout)
                out_rel = str(
                    (recipe.document.get("output") or {}).get(
                        "directory", "build/cookbooks"
                    )
                )
                manifest_path = repo_root / out_rel / "run-manifest.json"
                if not manifest_path.is_file():
                    raise CookbookRunError(
                        "Notebook did not produce run-manifest.json; "
                        "it should call bangladesh_cookbook.run_recipe"
                    )
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                console.print_json(json.dumps(manifest, ensure_ascii=False, indent=2))
                if manifest.get("validation", {}).get("passed") is not True:
                    failed = True
                continue
            result = run_recipe(
                recipe,
                repo_root=repo_root,
                parameters=parameters,
                source_path=source,
                offline=offline,
            )
        except (RecipeError, CookbookRunError, NotebookError, ValueError) as exc:
            console.print(f"[red]{recipe.id}: {exc}[/red]")
            failed = True
            continue
        console.print(f"[green]Run {result.run_id}:[/green] {result.records} record(s)")
        console.print(f"Dataset dir: {result.dataset_dir}")
        for warning in result.warnings:
            console.print(f"[yellow]warn:[/yellow] {warning}")
        for error in result.errors:
            console.print(f"[red]error:[/red] {error}")
        if result.errors:
            failed = True
    if failed:
        raise typer.Exit(1)


@cookbook_app.command("report")
def cookbook_report(
    dataset_id: str,
    root: Path = typer.Option(Path("build/cookbooks"), help="Cookbook output root"),
) -> None:
    """Show the run manifest and quality report for a staged dataset."""
    dataset_dir = root / dataset_id
    manifest_path = dataset_dir / "run-manifest.json"
    report_path = dataset_dir / "quality-report.json"
    if not manifest_path.is_file():
        console.print(f"[red]No run manifest at {manifest_path}[/red]")
        raise typer.Exit(1)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    console.print_json(json.dumps(manifest, ensure_ascii=False, indent=2))
    if report_path.is_file():
        report = json.loads(report_path.read_text(encoding="utf-8"))
        console.print("[bold]Quality report[/bold]")
        console.print_json(json.dumps(report, ensure_ascii=False, indent=2))


@cookbook_app.command("promote")
def cookbook_promote(
    dataset_id: str,
    root: Path = typer.Option(Path("build/cookbooks"), help="Cookbook output root"),
    datasets: Path = typer.Option(Path("datasets"), help="Published datasets root"),
    replace: bool = typer.Option(False, "--replace", help="Overwrite existing dataset"),
    force: bool = typer.Option(
        False, "--force", help="Promote even when validation reported errors"
    ),
) -> None:
    """Promote a validated staged dataset into datasets/."""
    try:
        target = promote_dataset(
            root / dataset_id,
            datasets,
            replace=replace,
            require_passed=not force,
        )
    except (PromotionError, ValueError, OSError) as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1) from exc
    console.print(f"[green]Promoted dataset:[/green] {target}")
    console.print(
        "License status remains pending_review; human review is required "
        "before marking the dataset verified."
    )
