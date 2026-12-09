# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""UTF-8 CSV exporter with deterministic columns and JSON-encoded nested values."""

from __future__ import annotations

import csv
import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from ._atomic import atomic_destination


def _cell(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def export_csv(records: Iterable[Mapping[str, Any]], destination: str | Path) -> Path:
    rows = list(records)
    if any(not isinstance(row, Mapping) for row in rows):
        raise TypeError("CSV export requires an iterable of mapping records")
    fields = sorted({str(key) for row in rows for key in row})
    with atomic_destination(destination) as (target, temporary):
        with temporary.open("w", encoding="utf-8-sig", newline="") as stream:
            if fields:
                writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="raise")
                writer.writeheader()
                writer.writerows(
                    {str(key): _cell(value) for key, value in row.items()}
                    for row in rows
                )
            stream.flush()
        return target
