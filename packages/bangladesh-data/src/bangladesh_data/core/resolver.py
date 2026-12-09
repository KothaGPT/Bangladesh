# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Canonical dataset ID parsing and alias resolution."""

from __future__ import annotations

from dataclasses import dataclass
import re

_DATASET_ID_RE = re.compile(r"^bd\.[a-z][a-z0-9_-]*(?:\.[a-z][a-z0-9_-]*)+$", re.ASCII)


@dataclass(frozen=True, slots=True)
class DatasetId:
    """A stable, namespaced Bangladesh dataset identifier."""

    country: str
    domain: str
    resource: str

    @classmethod
    def parse(cls, value: str) -> "DatasetId":
        if not isinstance(value, str) or not _DATASET_ID_RE.fullmatch(value):
            raise ValueError(f"Invalid Bangladesh dataset ID: {value!r}")
        parts = value.split(".")
        return cls(parts[0], parts[1], ".".join(parts[2:]))

    def __str__(self) -> str:
        return f"{self.country}.{self.domain}.{self.resource}"
