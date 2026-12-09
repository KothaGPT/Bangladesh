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
)
from bangladesh_search import search_records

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
