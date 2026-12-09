# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Dataset import workflow wrappers."""

from pathlib import Path
from typing import Any

from bangladesh_catalog.importer import create_dataset_from_file
from bangladesh_catalog.ingestion import parse_source
from bangladesh_data.exporters import export_json


def import_local_file(
    source: str | Path, destination: str | Path, *, format: str | None = None
) -> Path:
    """Parse a local approved source extract and write normalized UTF-8 JSON."""
    records: Any = parse_source(source, format)
    return export_json(records, destination)


__all__ = ["create_dataset_from_file", "import_local_file"]
