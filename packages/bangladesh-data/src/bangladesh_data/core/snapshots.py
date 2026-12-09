# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Atomic, deterministic snapshot manifest writing."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..exporters._atomic import atomic_destination


def write_snapshot(manifest: dict[str, Any], destination: str | Path) -> Path:
    """Write a UTF-8 JSON snapshot atomically, preserving existing files on failure."""
    if not isinstance(manifest, dict):
        raise TypeError("manifest must be a mapping")
    with atomic_destination(destination) as (target, temporary):
        temporary.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return target
