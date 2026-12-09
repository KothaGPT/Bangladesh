# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = [
    "pyproject.toml",
    "LICENSE",
    "packages/bangladesh-data/pyproject.toml",
    "packages/bangladesh-sdk/pyproject.toml",
    "packages/bangladesh-data/src/bangladesh_data/client.py",
    "packages/bangladesh-sdk/src/bangladesh_sdk/client.py",
]


def main() -> int:
    missing = [p for p in REQUIRED if not (ROOT / p).is_file()]
    if missing:
        print("Missing:\n" + "\n".join(missing))
        return 1
    print(f"Repository structure check passed ({len(REQUIRED)} paths)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
