# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Government domain resource."""

from .domain import DomainResource, AsyncDomainResource


class GovernmentResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "government")


class AsyncGovernmentResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "government")
