"""Transport domain resource."""

from .domain import DomainResource, AsyncDomainResource


class TransportResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "transport")


class AsyncTransportResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "transport")
