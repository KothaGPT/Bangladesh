# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Unicode-preserving YAML exporter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ._atomic import atomic_destination


def export_yaml(records: Any, destination: str | Path) -> Path:
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("Install bangladesh-data[yaml] to export YAML") from exc
    with atomic_destination(destination) as (target, temporary):
        temporary.write_text(
            yaml.safe_dump(records, allow_unicode=True, sort_keys=True, width=100),
            encoding="utf-8",
            newline="\n",
        )
        return target
