"""Education domain resource."""

from .domain import DomainResource, AsyncDomainResource


class EducationResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "education")


class AsyncEducationResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "education")
