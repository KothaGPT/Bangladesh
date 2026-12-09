# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Helpers for consistent API envelopes."""

from typing import Any


def unwrap_data(value: Any) -> Any:
    """Return the `data` field for this SDK's standard response envelope."""
    if isinstance(value, dict) and "data" in value and "meta" in value:
        return value["data"]
    return value
