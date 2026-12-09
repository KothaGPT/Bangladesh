# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Geographic coordinate and boundary models."""

from pydantic import Field
from .base import BangladeshModel


class Coordinates(BangladeshModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    crs: str = "EPSG:4326"
