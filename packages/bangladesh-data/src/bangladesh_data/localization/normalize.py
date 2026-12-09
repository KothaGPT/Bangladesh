# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import unicodedata


def normalize_text(value: str) -> str:
    """Return NFC-normalized text; this never translates or transliterates."""
    if not isinstance(value, str):
        raise TypeError("value must be str")
    return unicodedata.normalize("NFC", value)
