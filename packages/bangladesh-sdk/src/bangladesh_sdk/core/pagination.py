# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Helpers for offset/limit pagination envelopes."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Page:
    data: list[Any]
    total: int
    offset: int
    limit: int

    @property
    def has_more(self) -> bool:
        return self.offset + len(self.data) < self.total

    @classmethod
    def from_json(cls, value: dict[str, Any]) -> "Page":
        if not isinstance(value.get("data"), list) or not isinstance(
            value.get("meta"), dict
        ):
            raise ValueError("Invalid paginated API response")
        meta = value["meta"]
        return cls(
            value["data"],
            int(meta.get("total", len(value["data"]))),
            int(meta.get("offset", 0)),
            int(meta.get("limit", len(value["data"]))),
        )
