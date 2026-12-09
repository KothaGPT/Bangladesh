# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Parquet exporter using the optional PyArrow dependency."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ._atomic import atomic_destination


def export_parquet(
    records: Sequence[Mapping[str, Any]], destination: str | Path
) -> Path:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise RuntimeError(
            "Install bangladesh-data[parquet] to export Parquet"
        ) from exc
    if any(not isinstance(record, Mapping) for record in records):
        raise TypeError("Parquet export requires a sequence of mapping records")
    with atomic_destination(destination) as (target, temporary):
        table = pa.Table.from_pylist([dict(record) for record in records])
        pq.write_table(table, temporary)
        return target
