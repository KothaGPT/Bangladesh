# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from __future__ import annotations
from ._responses import unwrap_data
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..client import Bangladesh
    from ..async_client import AsyncBangladesh


class SearchResource:
    def __init__(self, client: "Bangladesh") -> None:
        self._client = client

    def query(self, q: str) -> Any:
        if self._client.config.offline:
            from .._search import search_records

            assert self._client._data is not None
            return search_records(
                self._client._data.list_datasets(), q, fields=("id", "name", "domain")
            )
        return unwrap_data(self._client._get("/v1/search", params={"q": q}))


class AsyncSearchResource:
    def __init__(self, client: "AsyncBangladesh") -> None:
        self._client = client

    async def query(self, q: str) -> Any:
        if self._client.config.offline:
            from .._search import search_records

            assert self._client._data is not None
            return search_records(
                self._client._data.list_datasets(), q, fields=("id", "name", "domain")
            )
        return unwrap_data(await self._client._get("/v1/search", params={"q": q}))
