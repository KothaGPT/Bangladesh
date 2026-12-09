# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""English search normalization helpers."""

import unicodedata


def normalize_english(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold().strip()
