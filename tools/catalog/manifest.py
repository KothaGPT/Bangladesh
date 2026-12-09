# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Generate catalog and runtime manifest artifacts."""

from __future__ import annotations

from pathlib import Path

from bangladesh_catalog import build_catalog


def build_manifests(
    source: str | Path,
    output: str | Path,
    *,
    strict: bool = True,
    sources_file: str | Path | None = None,
):
    return build_catalog(source, output, strict=strict, sources_file=sources_file)
