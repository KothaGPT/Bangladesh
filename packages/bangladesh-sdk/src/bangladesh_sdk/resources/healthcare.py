"""Healthcare domain resource."""

from .domain import DomainResource, AsyncDomainResource


class HealthcareResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "healthcare")


class AsyncHealthcareResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "healthcare")
