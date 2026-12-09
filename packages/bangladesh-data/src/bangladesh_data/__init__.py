# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Offline-first Bangladesh reference data."""

from .client import BangladeshData
from .config import DataConfig
from .exceptions import (
    BangladeshDataError,
    DatasetIntegrityError,
    DatasetNotFoundError,
    DatasetTooLargeError,
    InvalidDatasetError,
)
from .models.country import Country
from .version import __version__

__all__ = [
    "BangladeshData",
    "DataConfig",
    "Country",
    "BangladeshDataError",
    "DatasetIntegrityError",
    "DatasetNotFoundError",
    "DatasetTooLargeError",
    "InvalidDatasetError",
    "__version__",
]
