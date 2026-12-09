# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Standard API response envelope."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class APIResponse:
    data: Any
    meta: dict[str, Any]

    @classmethod
    def from_json(cls, value: Any) -> "APIResponse":
        if (
            not isinstance(value, dict)
            or "data" not in value
            or not isinstance(value.get("meta", {}), dict)
        ):
            raise ValueError("Response is not a Bangladesh API envelope")
        return cls(data=value["data"], meta=value.get("meta", {}))
