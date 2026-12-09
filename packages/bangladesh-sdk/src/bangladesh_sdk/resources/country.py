# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from __future__ import annotations
from ._responses import unwrap_data
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..client import Bangladesh
    from ..async_client import AsyncBangladesh


class CountryResource:
    def __init__(self, client: "Bangladesh") -> None:
        self._client = client

    def get(self) -> Any:
        if self._client.config.offline:
            assert self._client._data is not None
            return self._client._data.country().model_dump()
        return unwrap_data(self._client._get("/v1/country"))


class AsyncCountryResource:
    def __init__(self, client: "AsyncBangladesh") -> None:
        self._client = client

    async def get(self) -> Any:
        if self._client.config.offline:
            assert self._client._data is not None
            return self._client._data.country().model_dump()
        return unwrap_data(await self._client._get("/v1/country"))
