# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Convenient, offline-first Bangladesh geography methods."""

from __future__ import annotations

from typing import Any

from ..base import DomainView


class GeographyView(DomainView):
    def __init__(self, client: Any) -> None:
        super().__init__(client, "geography")

    def divisions(self) -> list[dict[str, Any]]:
        return self._client.get_divisions()

    def districts(self, division: str | None = None) -> list[dict[str, Any]]:
        return self._client.get_districts(division)

    def upazilas(self, district: str | None = None) -> list[dict[str, Any]]:
        return self._client.get_upazilas(district)

    def unions(self, upazila: str | None = None) -> list[dict[str, Any]]:
        records = self._client._optional_records("bd.geography.unions")
        if upazila is None:
            return records
        return [record for record in records if record.get("parent_id") == upazila]

    def children(self, parent_id: str) -> list[dict[str, Any]]:
        if not isinstance(parent_id, str) or not parent_id.strip():
            raise ValueError("parent_id must be a non-empty string")
        result: list[dict[str, Any]] = []
        for resource in ("districts", "upazilas", "unions", "villages"):
            for record in self._client._optional_records(f"bd.geography.{resource}"):
                if record.get("parent_id") == parent_id:
                    result.append(record)
        return result


__all__ = ["GeographyView"]
