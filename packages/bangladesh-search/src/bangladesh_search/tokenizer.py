# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

import unicodedata


def normalize_query(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("query must be a string")
    return unicodedata.normalize("NFC", value).casefold().strip()
