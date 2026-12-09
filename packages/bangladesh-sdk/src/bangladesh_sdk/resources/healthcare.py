# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Healthcare domain resource."""

from .domain import DomainResource, AsyncDomainResource


class HealthcareResource(DomainResource):
    def __init__(self, client):
        super().__init__(client, "healthcare")


class AsyncHealthcareResource(AsyncDomainResource):
    def __init__(self, client):
        super().__init__(client, "healthcare")
