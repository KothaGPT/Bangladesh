# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Address reference datasets."""

from .domain import DomainResource, AsyncDomainResource
from .._search import search_records


class AddressResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "address")

    def search(self, query: str, resource: str = "records"):
        if self._client.config.offline:
            assert self._client._data is not None
            if not self._client._data.registry.contains(f"bd.address.{resource}"):
                return []
        records = self.get(resource)
        if not isinstance(records, list):
            raise TypeError("Address dataset is not a record list")
        return search_records(
            records,
            query,
            fields=("id", "street", "locality", "formatted_bn", "formatted_en"),
        )


class AsyncAddressResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "address")

    async def search(self, query: str, resource: str = "records"):
        if self._client.config.offline:
            assert self._client._data is not None
            if not self._client._data.registry.contains(f"bd.address.{resource}"):
                return []
        records = await self.get(resource)
        if not isinstance(records, list):
            raise TypeError("Address dataset is not a record list")
        return search_records(
            records,
            query,
            fields=("id", "street", "locality", "formatted_bn", "formatted_en"),
        )
