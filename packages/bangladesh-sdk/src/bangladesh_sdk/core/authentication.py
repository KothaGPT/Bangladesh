# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Authentication header helpers."""

from dataclasses import dataclass, field
import re


@dataclass(frozen=True, slots=True)
class APIKeyAuth:
    api_key: str = field(repr=False)
    header_name: str = "X-API-Key"

    def __post_init__(self) -> None:
        if not self.api_key.strip():
            raise ValueError("API key cannot be empty")
        if any(ord(char) < 0x20 or ord(char) == 0x7F for char in self.api_key):
            raise ValueError("API key cannot contain control characters")
        if not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", self.header_name):
            raise ValueError("header_name must be a valid HTTP token")

    def headers(self) -> dict[str, str]:
        return {self.header_name: self.api_key}
