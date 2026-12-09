# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Generic domain resource adapter with bounded pagination."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast
from urllib.parse import quote

from ._responses import unwrap_data

if TYPE_CHECKING:
    from ..client import Bangladesh
    from ..async_client import AsyncBangladesh


def _page_args(offset: int, limit: int) -> None:
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError("offset must be a non-negative integer")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("limit must be an integer between 1 and 500")


def _slice(value: Any, offset: int, limit: int) -> Any:
    return value[offset : offset + limit] if isinstance(value, list) else value


class DomainResource:
    def __init__(self, client: "Bangladesh", domain: str) -> None:
        self._client = client
        self.domain = domain

    def datasets(self, *, offset: int = 0, limit: int = 100) -> list[dict[str, Any]]:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return self._client._data.domain(self.domain).datasets()[
                offset : offset + limit
            ]
        value = self._client._get(
            f"/v1/domains/{self.domain}/datasets", {"offset": offset, "limit": limit}
        )
        return cast(list[dict[str, Any]], unwrap_data(value))

    def get(self, resource: str, *, offset: int = 0, limit: int = 100) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            value = self._client._data.domain(self.domain).get(resource)
            return _slice(value, offset, limit)
        path = f"/v1/domains/{self.domain}/{quote(resource, safe='')}"
        return unwrap_data(self._client._get(path, {"offset": offset, "limit": limit}))

    def find(
        self,
        resource: str,
        field: str,
        value: Any,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        _page_args(offset, limit)
        if not isinstance(field, str) or not field:
            raise ValueError("field must be a non-empty string")
        if self._client.config.offline:
            assert self._client._data is not None
            records = self._client._data.domain(self.domain).get(resource)
            if not isinstance(records, list):
                raise TypeError("Dataset is not a record list")
            matches = [
                record
                for record in records
                if isinstance(record, dict) and record.get(field) == value
            ]
            return matches[offset : offset + limit]
        path = f"/v1/domains/{self.domain}/{quote(resource, safe='')}"
        result = self._client._get(
            path, {"field": field, "value": value, "offset": offset, "limit": limit}
        )
        records = unwrap_data(result)
        if not isinstance(records, list):
            raise TypeError("API returned a non-list dataset for a filtered lookup")
        return records


class AsyncDomainResource:
    def __init__(self, client: "AsyncBangladesh", domain: str) -> None:
        self._client = client
        self.domain = domain

    async def datasets(self, *, offset: int = 0, limit: int = 100) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return self._client._data.domain(self.domain).datasets()[
                offset : offset + limit
            ]
        value = await self._client._get(
            f"/v1/domains/{self.domain}/datasets", {"offset": offset, "limit": limit}
        )
        return unwrap_data(value)

    async def get(self, resource: str, *, offset: int = 0, limit: int = 100) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            value = self._client._data.domain(self.domain).get(resource)
            return _slice(value, offset, limit)
        path = f"/v1/domains/{self.domain}/{quote(resource, safe='')}"
        return unwrap_data(
            await self._client._get(path, {"offset": offset, "limit": limit})
        )

    async def find(
        self,
        resource: str,
        field: str,
        value: Any,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        _page_args(offset, limit)
        if not isinstance(field, str) or not field:
            raise ValueError("field must be a non-empty string")
        if self._client.config.offline:
            assert self._client._data is not None
            records = self._client._data.domain(self.domain).get(resource)
            if not isinstance(records, list):
                raise TypeError("Dataset is not a record list")
            matches = [
                record
                for record in records
                if isinstance(record, dict) and record.get(field) == value
            ]
            return matches[offset : offset + limit]
        path = f"/v1/domains/{self.domain}/{quote(resource, safe='')}"
        result = await self._client._get(
            path, {"field": field, "value": value, "offset": offset, "limit": limit}
        )
        records = unwrap_data(result)
        if not isinstance(records, list):
            raise TypeError("API returned a non-list dataset for a filtered lookup")
        return records
