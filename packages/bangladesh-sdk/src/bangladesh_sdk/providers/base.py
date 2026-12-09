# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Provider interface for optional data service integrations."""

from typing import Any, Protocol


class DataProvider(Protocol):
    name: str

    def get(self, resource: str, **params: Any) -> Any: ...
