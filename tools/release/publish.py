# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Validate built distribution artifacts before a CI publisher uploads them."""

from __future__ import annotations

import argparse
from pathlib import Path

from .version import validate_version


def validate_distributions(
    package: str, version: str, directory: str | Path
) -> list[Path]:
    """Require an exact sdist and at least one correctly named wheel."""
    version = validate_version(version)
    if not package or any(
        char not in "abcdefghijklmnopqrstuvwxyz0123456789-" for char in package
    ):
        raise ValueError(f"Invalid distribution name: {package!r}")
    root = Path(directory)
    if not root.is_dir():
        raise ValueError(f"Distribution directory does not exist: {root}")

    normalized = package.replace("-", "_")
    prefix = f"{normalized}-{version}"
    sdist_name = f"{prefix}.tar.gz"
    sdists = [
        path for path in root.iterdir() if path.is_file() and path.name == sdist_name
    ]
    wheels = [
        path
        for path in root.iterdir()
        if path.is_file()
        and path.name.startswith(f"{prefix}-")
        and path.name.endswith(".whl")
    ]
    if len(sdists) != 1 or not wheels:
        found = ", ".join(path.name for path in sorted(sdists + wheels)) or "none"
        raise ValueError(
            f"Expected exactly one {sdist_name} and at least one wheel for "
            f"{package} {version}; found: {found}"
        )
    return sorted(sdists + wheels)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Python distribution build artifacts"
    )
    parser.add_argument("--package", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--directory", default="dist")
    args = parser.parse_args()
    try:
        artifacts = validate_distributions(args.package, args.version, args.directory)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    for artifact in artifacts:
        print(artifact)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
