# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Top-level asynchronous SDK client."""

from __future__ import annotations
from typing import Any
from copy import deepcopy
import re
import httpx
from bangladesh_data import BangladeshData
from .config import SDKConfig, RetryPolicy
from .core.transport import AsyncTransport
from .core.base_client import validate_request_path
from .core.request import make_cache_key
from .core.authentication import APIKeyAuth
from .cache.memory import MemoryCache
from .exceptions import OfflineModeError
from .resources.country import AsyncCountryResource
from .resources.geography import AsyncGeographyResource
from .resources.search import AsyncSearchResource
from .resources.domain import AsyncDomainResource
from .resources.address import AsyncAddressResource
from .resources.postal import AsyncPostalResource
from .resources.government import AsyncGovernmentResource
from .resources.education import AsyncEducationResource
from .resources.healthcare import AsyncHealthcareResource
from .resources.transport import AsyncTransportResource


class AsyncBangladesh:
    """Async SDK client; local dataset reads remain synchronous file reads."""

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
        self._http: httpx.AsyncClient | None = None
        self._transport: AsyncTransport | None = None
        if not offline:
            assert self.config.base_url is not None
            headers = {"Accept": "application/json", "Accept-Language": language}
            if api_key:
                headers.update(APIKeyAuth(api_key).headers())
            self._http = httpx.AsyncClient(
                base_url=self.config.base_url,
                timeout=timeout,
                headers=headers,
                follow_redirects=False,
            )
            self._transport = AsyncTransport(self._http, self.config.retry)
        self.country = AsyncCountryResource(self)
        self.geo = AsyncGeographyResource(self)
        self.search = AsyncSearchResource(self)
        self.address = AsyncAddressResource(self)
        self.postal = AsyncPostalResource(self)
        self.government = AsyncGovernmentResource(self)
        self.education = AsyncEducationResource(self)
        self.healthcare = AsyncHealthcareResource(self)
        self.transport = AsyncTransportResource(self)
        self._closed = False

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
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
        result = await self._transport.get(safe_path, params=params)
        if self._cache is not None:
            self._cache.set(key, deepcopy(result))
        return result

    def domain(self, name: str) -> AsyncDomainResource:
        aliases = {"geo": "geography", "health": "healthcare"}
        normalized = aliases.get(name.lower(), name.lower())
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", normalized):
            raise ValueError(
                "Invalid domain name; use lowercase ASCII letters, digits, '_' or '-'"
            )
        return AsyncDomainResource(self, normalized)

    async def aclose(self) -> None:
        if not self._closed:
            if self._http is not None:
                await self._http.aclose()
            self._closed = True

    async def __aenter__(self) -> "AsyncBangladesh":
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.aclose()
