# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Validate a package release tag, version, changelog, and build metadata."""

from __future__ import annotations

import argparse
from pathlib import Path

from .changelog import validate_changelog
from .version import validate_release_tag


def validate_release(package: str, tag: str, root: str | Path | None = None) -> str:
    version = validate_release_tag(package, tag, root)
    validate_changelog(package, version, root)
    return version


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", required=True)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()
    try:
        version = validate_release(args.package, args.tag)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"Release metadata valid: {args.package} {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
