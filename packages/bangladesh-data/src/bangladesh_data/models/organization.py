# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Government and public organization reference model."""

from .base import BangladeshModel
from .localized import LocalizedName


class Organization(BangladeshModel):
    id: str
    name: LocalizedName
    organization_type: str | None = None
    parent_id: str | None = None
    website: str | None = None
