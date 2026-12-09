# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Geographic resources for divisions, districts and upazilas."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ._responses import unwrap_data
from .domain import _page_args

if TYPE_CHECKING:
    from ..client import Bangladesh
    from ..async_client import AsyncBangladesh


def _local_page(
    records: list[dict[str, Any]], offset: int, limit: int
) -> list[dict[str, Any]]:
    return records[offset : offset + limit]


class GeographyResource:
    def __init__(self, client: "Bangladesh") -> None:
        self._client = client

    def divisions(self, *, offset: int = 0, limit: int = 100) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return _local_page(self._client._data.get_divisions(), offset, limit)
        return unwrap_data(
            self._client._get("/v1/divisions", {"offset": offset, "limit": limit})
        )

    def districts(
        self, division: str | None = None, *, offset: int = 0, limit: int = 100
    ) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return _local_page(
                self._client._data.get_districts(division), offset, limit
            )
        params: dict[str, Any] = {"offset": offset, "limit": limit}
        if division is not None:
            params["division"] = division
        return unwrap_data(self._client._get("/v1/districts", params=params))

    def upazilas(
        self, district: str | None = None, *, offset: int = 0, limit: int = 100
    ) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return _local_page(self._client._data.get_upazilas(district), offset, limit)
        params: dict[str, Any] = {"offset": offset, "limit": limit}
        if district is not None:
            params["district"] = district
        return unwrap_data(self._client._get("/v1/upazilas", params=params))


class AsyncGeographyResource:
    def __init__(self, client: "AsyncBangladesh") -> None:
        self._client = client

    async def divisions(self, *, offset: int = 0, limit: int = 100) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return _local_page(self._client._data.get_divisions(), offset, limit)
        return unwrap_data(
            await self._client._get("/v1/divisions", {"offset": offset, "limit": limit})
        )

    async def districts(
        self, division: str | None = None, *, offset: int = 0, limit: int = 100
    ) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return _local_page(
                self._client._data.get_districts(division), offset, limit
            )
        params: dict[str, Any] = {"offset": offset, "limit": limit}
        if division is not None:
            params["division"] = division
        return unwrap_data(await self._client._get("/v1/districts", params=params))

    async def upazilas(
        self, district: str | None = None, *, offset: int = 0, limit: int = 100
    ) -> Any:
        _page_args(offset, limit)
        if self._client.config.offline:
            assert self._client._data is not None
            return _local_page(self._client._data.get_upazilas(district), offset, limit)
        params: dict[str, Any] = {"offset": offset, "limit": limit}
        if district is not None:
            params["district"] = district
        return unwrap_data(await self._client._get("/v1/upazilas", params=params))
