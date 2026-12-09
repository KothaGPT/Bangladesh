# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Validated, immutable request options for same-origin SDK transports."""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from urllib.parse import urlencode
from urllib.parse import unquote, urlsplit
from typing import Any


@dataclass(frozen=True, slots=True)
class RequestOptions:
    method: str
    path: str
    params: dict[str, Any] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        method = self.method.upper()
        if method not in {"GET", "HEAD"}:
            raise ValueError("Only safe read methods are supported by this SDK")
        if (
            not self.path.startswith("/")
            or self.path.startswith("//")
            or "\\" in self.path
        ):
            raise ValueError("path must be a same-origin absolute path")
        if "?" in self.path or "#" in self.path:
            raise ValueError(
                "Pass query parameters separately; path cannot contain '?' or '#'"
            )
        if any(ord(char) < 0x20 or ord(char) == 0x7F for char in self.path):
            raise ValueError("path cannot contain control characters")
        parsed = urlsplit(self.path)
        if parsed.scheme or parsed.netloc:
            raise ValueError("absolute URLs are not allowed in request paths")
        decoded_segments = unquote(parsed.path).split("/")
        if any(segment in {".", ".."} for segment in decoded_segments):
            raise ValueError("dot segments are not allowed in request paths")
        object.__setattr__(self, "method", method)
        object.__setattr__(self, "params", dict(self.params))
        object.__setattr__(self, "headers", dict(self.headers))


def make_cache_key(
    *,
    base_url: str | None,
    language: str,
    api_key: str | None,
    path: str,
    params: dict[str, Any] | None = None,
) -> str:
    """Build a cache key scoped to endpoint, locale, and credential identity."""
    credential_scope = (
        hashlib.sha256(api_key.encode("utf-8")).hexdigest() if api_key else "anonymous"
    )
    query = urlencode(sorted((params or {}).items()), doseq=True)
    return "\n".join((base_url or "offline", language, credential_scope, path, query))
