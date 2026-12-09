# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Address search over installed reference datasets."""

from __future__ import annotations

import unicodedata
from typing import Any

from ..base import DomainView


class AddressView(DomainView):
    def __init__(self, client: Any) -> None:
        super().__init__(client, "address")

    def search(
        self, query: str, resource: str = "records", *, limit: int = 50
    ) -> list[dict[str, Any]]:
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        dataset_id = f"bd.address.{resource}"
        if not self._client.registry.contains(dataset_id):
            return []
        records = self._client.get_dataset(dataset_id)
        if not isinstance(records, list):
            raise TypeError("Address dataset must contain an array of records")
        needle = unicodedata.normalize("NFC", query).casefold().strip()
        if not needle:
            return []
        fields = ("id", "street", "locality", "formatted_bn", "formatted_en")
        results = []
        for record in records:
            if not isinstance(record, dict):
                continue
            values = [str(record.get(field, "")) for field in fields]
            if any(
                needle in unicodedata.normalize("NFC", value).casefold()
                for value in values
            ):
                results.append(record)
                if len(results) >= limit:
                    break
        return results


__all__ = ["AddressView"]
