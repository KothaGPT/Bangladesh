# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from pathlib import Path
from bangladesh_catalog.validation import validate_dataset_tree


def main() -> int:
    errors = validate_dataset_tree(Path("datasets"))
    for error in errors:
        print(error)
    if not errors:
        print("Dataset validation passed.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
