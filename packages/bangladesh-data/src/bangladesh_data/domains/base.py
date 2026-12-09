# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Generic access to a domain's registered datasets."""

from __future__ import annotations
from typing import TYPE_CHECKING, Any
import re
from ..core.resolver import DatasetId

if TYPE_CHECKING:
    from ..client import BangladeshData


class DomainView:
    def __init__(self, client: BangladeshData, name: str) -> None:
        normalized = name.lower()
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", normalized):
            raise ValueError(
                "Invalid domain name; use lowercase ASCII letters, digits, '_' or '-'"
            )
        self._client = client
        self.name = normalized

    def datasets(self) -> list[dict[str, Any]]:
        prefix = f"bd.{self.name}."
        return [
            item
            for item in self._client.list_datasets()
            if item["id"].startswith(prefix)
        ]

    def get(self, resource: str) -> Any:
        dataset_id = (
            resource if resource.startswith("bd.") else f"bd.{self.name}.{resource}"
        )
        parsed = DatasetId.parse(dataset_id)
        if parsed.domain != self.name:
            raise ValueError(
                f"Dataset {dataset_id!r} does not belong to domain {self.name!r}"
            )
        entry = self._client.registry.get_metadata(dataset_id)
        return self._client.get_dataset(entry["id"])

    def find(self, resource: str, field: str, value: Any) -> list[dict[str, Any]]:
        records = self.get(resource)
        if not isinstance(records, list):
            raise TypeError(f"Dataset {resource!r} is not a record list")
        return [
            record
            for record in records
            if isinstance(record, dict) and record.get(field) == value
        ]
