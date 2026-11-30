"""Postal dataset resource."""

from .domain import DomainResource, AsyncDomainResource


class PostalResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "postal")

    def lookup(self, code: str):
        if self._client.config.offline:
            assert self._client._data is not None
            if not self._client._data.registry.contains("bd.postal.codes"):
                return []
        return self.find("codes", "code", code)


class AsyncPostalResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "postal")

    async def lookup(self, code: str):
        if self._client.config.offline:
            assert self._client._data is not None
            if not self._client._data.registry.contains("bd.postal.codes"):
                return []
        return await self.find("codes", "code", code)
