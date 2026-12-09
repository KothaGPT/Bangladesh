# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""FastAPI dependencies."""

from typing import cast

from fastapi import Request
from bangladesh_data import BangladeshData


def get_data(request: Request) -> BangladeshData:
    return cast(BangladeshData, request.app.state.data)
