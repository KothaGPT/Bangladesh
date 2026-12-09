# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Education, healthcare, and public institution model."""

from .base import BangladeshModel
from .localized import LocalizedName


class Institution(BangladeshModel):
    id: str
    name: LocalizedName
    institution_type: str
    district_id: str | None = None
    upazila_id: str | None = None
    website: str | None = None
