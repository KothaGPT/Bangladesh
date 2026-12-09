# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Build the workspace dataset catalog and runtime manifest."""

from __future__ import annotations

import argparse
from pathlib import Path

from bangladesh_catalog import build_catalog
from .index import build_search_index


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Bangladesh dataset catalogs")
    parser.add_argument("--source", default="datasets")
    parser.add_argument("--output", default="build/catalog")
    parser.add_argument("--sources", default="sources/registry.yaml")
    parser.add_argument("--no-strict", action="store_true")
    parser.add_argument("--index", action="store_true")
    args = parser.parse_args()
    sources = Path(args.sources)
    result = build_catalog(
        args.source,
        args.output,
        strict=not args.no_strict,
        sources_file=sources if sources.is_file() else None,
    )
    if args.index:
        build_search_index(
            Path(args.output) / "catalog.json", Path(args.output) / "search-index.json"
        )
    print(f"Built {result['count']} dataset metadata entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
