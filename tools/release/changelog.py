# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Release changelog checks."""

from __future__ import annotations

from pathlib import Path


def validate_changelog(
    package: str, version: str, root: str | Path | None = None
) -> Path:
    base = (
        Path(root).resolve()
        if root is not None
        else Path(__file__).resolve().parents[2]
    )
    path = base / "packages" / package / "CHANGELOG.md"
    if not path.is_file():
        raise FileNotFoundError(path)
    content = path.read_text(encoding="utf-8")
    headings = {line.strip() for line in content.splitlines() if line.startswith("## ")}
    if f"## {version}" not in headings:
        raise ValueError(f"{path} must contain a '## {version}' release heading")
    return path
