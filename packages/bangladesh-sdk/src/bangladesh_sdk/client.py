# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Top-level synchronous SDK client."""

from __future__ import annotations
from typing import Any
from copy import deepcopy
import re
import httpx
from bangladesh_data import BangladeshData
from .config import SDKConfig, RetryPolicy
from .core.transport import SyncTransport
from .core.base_client import validate_request_path
from .core.request import make_cache_key
from .core.authentication import APIKeyAuth
from .cache.memory import MemoryCache
from .exceptions import OfflineModeError
from .resources.country import CountryResource
from .resources.geography import GeographyResource
from .resources.search import SearchResource
from .resources.domain import DomainResource
from .resources.address import AddressResource
from .resources.postal import PostalResource
from .resources.government import GovernmentResource
from .resources.education import EducationResource
from .resources.healthcare import HealthcareResource
from .resources.transport import TransportResource


class Bangladesh:
    """Client for Bangladesh APIs and local datasets.

    Offline mode is the default and never performs network I/O. Online mode
    requires an explicit HTTPS base URL (HTTP is allowed for localhost only).
    """

    def __init__(
        self,
        *,
        base_url: str | None = None,
        language: str = "bn-BD",
        offline: bool = True,
        timeout: float = 10.0,
        api_key: str | None = None,
        retry: RetryPolicy | None = None,
        data_dir: str | None = None,
        manifest_path: str | None = None,
        max_file_bytes: int | None = None,
        cache: MemoryCache | None = None,
    ) -> None:
        self._cache = cache
        self.config = SDKConfig(
            base_url=base_url.rstrip("/") if base_url else None,
            language=language,
            offline=offline,
            timeout=timeout,
            api_key=api_key,
            retry=retry or RetryPolicy(),
        )
        self._data = (
            BangladeshData(
                language=language,
                data_dir=data_dir,
                manifest_path=manifest_path,
                max_file_bytes=max_file_bytes,
            )
            if offline
            else None
        )
        self._http: httpx.Client | None = None
        self._transport: SyncTransport | None = None
        if not offline:
            assert self.config.base_url is not None
            headers = {"Accept": "application/json", "Accept-Language": language}
            if api_key:
                headers.update(APIKeyAuth(api_key).headers())
            self._http = httpx.Client(
                base_url=self.config.base_url,
                timeout=timeout,
                headers=headers,
                follow_redirects=False,
            )
            self._transport = SyncTransport(self._http, self.config.retry)
        self.country = CountryResource(self)
        self.geo = GeographyResource(self)
        self.search = SearchResource(self)
        self.address = AddressResource(self)
        self.postal = PostalResource(self)
        self.government = GovernmentResource(self)
        self.education = EducationResource(self)
        self.healthcare = HealthcareResource(self)
        self.transport = TransportResource(self)
        self._closed = False

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        if self.config.offline:
            raise OfflineModeError("Network access is disabled in offline mode")
        if self._closed:
            raise RuntimeError("Client is closed")
        safe_path = validate_request_path(path)
        assert self._transport is not None
        key = make_cache_key(
            base_url=self.config.base_url,
            language=self.config.language,
            api_key=self.config.api_key,
            path=safe_path,
            params=params,
        )
        if self._cache is not None:
            cached = self._cache.get(key)
            if cached is not None:
                return deepcopy(cached)
        result = self._transport.get(safe_path, params=params)
        if self._cache is not None:
            self._cache.set(key, deepcopy(result))
        return result

    def domain(self, name: str) -> DomainResource:
        aliases = {"geo": "geography", "health": "healthcare"}
        normalized = aliases.get(name.lower(), name.lower())
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", normalized):
            raise ValueError(
                "Invalid domain name; use lowercase ASCII letters, digits, '_' or '-'"
            )
        return DomainResource(self, normalized)

    def close(self) -> None:
        if not self._closed:
            if self._http is not None:
                self._http.close()
            self._closed = True

    def __enter__(self) -> "Bangladesh":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()
