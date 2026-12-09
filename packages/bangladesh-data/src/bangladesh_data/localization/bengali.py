# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Bengali-specific text normalization helpers."""

from .normalize import normalize_text


def normalize_bengali(value: str) -> str:
    return normalize_text(value)
