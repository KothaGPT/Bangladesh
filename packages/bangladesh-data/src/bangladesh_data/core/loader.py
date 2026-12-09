# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Bounded JSON loader for dataset tooling."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_MAX_BYTES = 536_870_912


def load_json(path: str | Path, *, max_bytes: int = DEFAULT_MAX_BYTES) -> Any:
    """Load JSON without reading more than ``max_bytes`` from disk."""
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    source = Path(path)
    with source.open("rb") as stream:
        raw = stream.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError(f"JSON file exceeds configured limit of {max_bytes} bytes")
    return json.loads(raw.decode("utf-8-sig"))
