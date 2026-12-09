# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""UTF-8 JSON exporter."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ._atomic import atomic_destination


def export_json(records: Any, destination: str | Path) -> Path:
    with atomic_destination(destination) as (target, temporary):
        with temporary.open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(records, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
        return target
