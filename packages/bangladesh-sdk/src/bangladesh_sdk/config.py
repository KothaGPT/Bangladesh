# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Validated sync/async SDK configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from urllib.parse import urlsplit


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay: float = 0.2
    max_delay: float = 2.0
    retry_statuses: tuple[int, ...] = (408, 425, 429, 500, 502, 503, 504)

    def __post_init__(self) -> None:
        if (
            isinstance(self.max_attempts, bool)
            or not isinstance(self.max_attempts, int)
            or not 1 <= self.max_attempts <= 10
        ):
            raise ValueError("max_attempts must be an integer between 1 and 10")
        for name, value in (
            ("base_delay", self.base_delay),
            ("max_delay", self.max_delay),
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{name} must be a finite number")
        if self.base_delay < 0 or self.max_delay < 0:
            raise ValueError("retry delays cannot be negative")
        if not isinstance(self.retry_statuses, (tuple, list)):
            raise ValueError(
                "retry_statuses must be a tuple or list of HTTP status codes"
            )
        if any(
            isinstance(status, bool)
            or not isinstance(status, int)
            or status < 100
            or status > 599
            for status in self.retry_statuses
        ):
            raise ValueError("retry status codes must be valid HTTP status codes")
        object.__setattr__(
            self, "retry_statuses", tuple(dict.fromkeys(self.retry_statuses))
        )


@dataclass(frozen=True, slots=True)
class SDKConfig:
    base_url: str | None = None
    language: str = "bn-BD"
    offline: bool = True
    timeout: float = 10.0
    api_key: str | None = field(default=None, repr=False)
    retry: RetryPolicy = RetryPolicy()

    def __post_init__(self) -> None:
        if not isinstance(self.offline, bool):
            raise ValueError("offline must be a boolean")
        if self.base_url is not None and not isinstance(self.base_url, str):
            raise ValueError("base_url must be a string or None")
        if self.retry is not None and not isinstance(self.retry, RetryPolicy):
            raise ValueError("retry must be a RetryPolicy")
        if self.language not in {"bn-BD", "en-BD", "bn", "en"}:
            raise ValueError("language must be bn-BD, en-BD, bn, or en")
        if (
            isinstance(self.timeout, bool)
            or not isinstance(self.timeout, (int, float))
            or not math.isfinite(self.timeout)
            or self.timeout <= 0
        ):
            raise ValueError("timeout must be a finite number greater than zero")
        if self.api_key is not None:
            if (
                not isinstance(self.api_key, str)
                or not self.api_key.strip()
                or any(ord(char) < 0x20 or ord(char) == 0x7F for char in self.api_key)
            ):
                raise ValueError(
                    "api_key must be a non-empty string without control characters"
                )
        if not self.offline:
            if not self.base_url:
                raise ValueError("base_url is required when offline=False")
            if (
                any(
                    char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F
                    for char in self.base_url
                )
                or "\\" in self.base_url
            ):
                raise ValueError(
                    "base_url cannot contain whitespace, control characters, or backslashes"
                )
            parsed = urlsplit(self.base_url)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or any(char.isspace() for char in parsed.hostname)
            ):
                raise ValueError("base_url must be an absolute HTTP(S) URL")
            if parsed.username or parsed.password or parsed.query or parsed.fragment:
                raise ValueError(
                    "base_url must not contain credentials, query, or fragment"
                )
            if parsed.path not in {"", "/"}:
                raise ValueError("base_url must be an origin without a path prefix")
            try:
                port = parsed.port
            except ValueError as exc:
                raise ValueError("base_url contains an invalid port") from exc
            if port is not None and not 1 <= port <= 65535:
                raise ValueError("base_url port must be between 1 and 65535")
            if any(ord(char) < 0x20 or ord(char) == 0x7F for char in self.base_url):
                raise ValueError("base_url cannot contain control characters")
            local_hosts = {"localhost", "127.0.0.1", "::1"}
            if parsed.scheme == "http" and parsed.hostname not in local_hosts:
                raise ValueError("Non-local online base URLs must use HTTPS")
