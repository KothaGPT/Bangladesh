# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Verify duplicated schema distribution assets match the canonical schema."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = (
    ROOT
    / "packages/bangladesh-schema/src/bangladesh_schema/schemas/dataset.schema.json"
)
COPIES = (ROOT / "datasets/schemas/dataset.schema.json",)


def main() -> int:
    canonical = json.loads(CANONICAL.read_text(encoding="utf-8"))
    errors: list[str] = []
    for path in COPIES:
        try:
            actual = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
            continue
        if actual != canonical:
            errors.append(
                f"{path.relative_to(ROOT)} differs from the canonical dataset schema"
            )
    if errors:
        print("Schema consistency check failed:")
        print("\n".join(f" - {error}" for error in errors))
        return 1
    print(f"Schema consistency check passed ({1 + len(COPIES)} copies checked)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
