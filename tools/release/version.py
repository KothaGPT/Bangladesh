# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Package version and release-tag validation helpers."""

from __future__ import annotations

import re
from pathlib import Path

_PACKAGE_DIR = Path(__file__).resolve().parents[2] / "packages"
_SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


def validate_version(value: str) -> str:
    if not _SEMVER.fullmatch(value):
        raise ValueError(f"Version must be strict SemVer MAJOR.MINOR.PATCH: {value!r}")
    return value


def package_project_file(package: str, root: str | Path | None = None) -> Path:
    if not re.fullmatch(r"bangladesh-[a-z0-9-]+", package):
        raise ValueError(f"Unsupported package name: {package!r}")
    base = Path(root).resolve() if root is not None else _PACKAGE_DIR.parent
    path = base / "packages" / package / "pyproject.toml"
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def read_package_version(package: str, root: str | Path | None = None) -> str:
    content = package_project_file(package, root).read_text(encoding="utf-8")
    project_section = re.search(r"(?ms)^\[project\]\s*(.*?)(?=^\[|\Z)", content)
    if project_section is None:
        raise ValueError(f"{package} has no [project] section")
    match = re.search(r'(?m)^version\s*=\s*"([^"]+)"\s*$', project_section.group(1))
    if match is None:
        raise ValueError(f"{package} has no static [project].version")
    return validate_version(match.group(1))


def validate_release_tag(package: str, tag: str, root: str | Path | None = None) -> str:
    match = re.fullmatch(re.escape(package) + r"-v(.+)", tag)
    if match is None:
        raise ValueError(f"Release tag must be {package}-vX.Y.Z")
    tag_version = validate_version(match.group(1))
    project_version = read_package_version(package, root)
    if tag_version != project_version:
        raise ValueError(
            f"Release tag version {tag_version} does not match {package} pyproject version {project_version}"
        )
    return tag_version
