# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from pathlib import Path


def discover(root: str | Path = "datasets") -> list[Path]:
    return sorted(Path(root).rglob("dataset.json"))
