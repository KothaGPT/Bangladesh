# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Postal code lookup over installed datasets."""

from __future__ import annotations

from typing import Any

from ..base import DomainView


class PostalView(DomainView):
    def __init__(self, client: Any) -> None:
        super().__init__(client, "postal")

    def lookup(self, code: str) -> list[dict[str, Any]]:
        if not isinstance(code, str) or not code.strip():
            raise ValueError("postal code must be a non-empty string")
        if not self._client.registry.contains("bd.postal.codes"):
            return []
        records = self._client.get_dataset("bd.postal.codes")
        if not isinstance(records, list):
            raise TypeError("Postal code dataset must contain an array of records")
        return [
            record
            for record in records
            if isinstance(record, dict) and str(record.get("code", "")) == code
        ]


__all__ = ["PostalView"]
