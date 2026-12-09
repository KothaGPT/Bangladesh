# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import argparse
from .builder import build_catalog


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a Bangladesh dataset catalog")
    parser.add_argument("--source", default="datasets")
    parser.add_argument("--output", default="build/catalog")
    parser.add_argument("--no-strict", action="store_true")
    args = parser.parse_args()
    result = build_catalog(args.source, args.output, strict=not args.no_strict)
    print(f"Built catalog with {result['count']} dataset(s)")
