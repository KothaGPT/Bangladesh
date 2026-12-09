# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Stable country identity metadata."""

from .base import BangladeshModel


class Country(BangladeshModel):
    id: str = "BD"
    code: str = "BD"
    alpha3: str = "BGD"
    name: str
    name_bn: str = "বাংলাদেশ"
    name_en: str = "Bangladesh"
    locale: str = "bn-BD"
