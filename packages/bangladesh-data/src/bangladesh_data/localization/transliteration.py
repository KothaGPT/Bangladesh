# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Transliteration is intentionally not guessed; provide reviewed mappings."""

from typing import Mapping


def transliterate(value: str, mapping: Mapping[str, str]) -> str:
    if not mapping:
        return value
    return "".join(mapping.get(char, char) for char in value)
