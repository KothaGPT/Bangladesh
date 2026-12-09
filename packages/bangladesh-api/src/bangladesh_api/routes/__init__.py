# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from .health import router as health_router
from .country import router as country_router
from .datasets import router as datasets_router
from .geography import router as geography_router
from .search import router as search_router

__all__ = [
    "health_router",
    "country_router",
    "datasets_router",
    "geography_router",
    "search_router",
]
