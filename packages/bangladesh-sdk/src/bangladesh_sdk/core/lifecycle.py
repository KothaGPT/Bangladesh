# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Simple, explicit client lifecycle state."""

from enum import Enum


class ClientState(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
