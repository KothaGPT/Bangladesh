# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Transport domain resource."""

from .domain import DomainResource, AsyncDomainResource


class TransportResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "transport")


class AsyncTransportResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "transport")
