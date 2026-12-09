# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from pathlib import Path
from bangladesh_catalog.geography import validate_geography_integrity
from bangladesh_catalog.validation import validate_dataset_tree


def main() -> int:
    errors = validate_dataset_tree(Path("datasets"))
    for error in errors:
        print(error)
    warnings = validate_geography_integrity(Path("datasets"))
    if warnings:
        print("Geographic integrity warnings:")
        for warning in warnings:
            print(f"  warning: {warning}")
    if not errors:
        print("Dataset validation passed.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
