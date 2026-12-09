# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Retry-aware HTTPX transport wrapper for safe GET requests."""

from __future__ import annotations
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
import httpx
from ..config import RetryPolicy
from ..exceptions import APIError, NetworkError


def _retry_delay(response: httpx.Response, attempt: int, policy: RetryPolicy) -> float:
    """Honor numeric or HTTP-date Retry-After values, bounded by policy."""
    header = response.headers.get("Retry-After")
    if header:
        try:
            delay = max(0.0, float(header))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(header)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                delay = max(
                    0.0, (retry_at - datetime.now(timezone.utc)).total_seconds()
                )
            except (TypeError, ValueError, OverflowError):
                delay = policy.base_delay * (2**attempt)
    else:
        delay = policy.base_delay * (2**attempt)
    return min(delay, policy.max_delay)


class SyncTransport:
    def __init__(self, client: httpx.Client, retry: RetryPolicy) -> None:
        self.client = client
        self.retry = retry

    def get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        for attempt in range(self.retry.max_attempts):
            try:
                response = self.client.get(path, params=params)
                if (
                    response.status_code in self.retry.retry_statuses
                    and attempt + 1 < self.retry.max_attempts
                ):
                    time.sleep(_retry_delay(response, attempt, self.retry))
                    continue
                response.raise_for_status()
                try:
                    return response.json()
                except ValueError as exc:
                    raise APIError(
                        "API returned invalid JSON", status_code=response.status_code
                    ) from exc
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                if attempt + 1 >= self.retry.max_attempts:
                    raise NetworkError(
                        f"Request failed after {attempt + 1} attempt(s): {exc}"
                    ) from exc
                time.sleep(
                    min(self.retry.base_delay * (2**attempt), self.retry.max_delay)
                )
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                raise APIError(
                    f"API request failed with HTTP {status}",
                    status_code=status,
                    response=exc.response.text[:1000],
                ) from exc
        raise NetworkError("Request attempts exhausted")


class AsyncTransport:
    def __init__(self, client: httpx.AsyncClient, retry: RetryPolicy) -> None:
        self.client = client
        self.retry = retry

    async def get(self, path: str, *, params: dict[str, Any] | None = None) -> Any:
        import asyncio

        for attempt in range(self.retry.max_attempts):
            try:
                response = await self.client.get(path, params=params)
                if (
                    response.status_code in self.retry.retry_statuses
                    and attempt + 1 < self.retry.max_attempts
                ):
                    await asyncio.sleep(_retry_delay(response, attempt, self.retry))
                    continue
                response.raise_for_status()
                try:
                    return response.json()
                except ValueError as exc:
                    raise APIError(
                        "API returned invalid JSON", status_code=response.status_code
                    ) from exc
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                if attempt + 1 >= self.retry.max_attempts:
                    raise NetworkError(
                        f"Request failed after {attempt + 1} attempt(s): {exc}"
                    ) from exc
                await asyncio.sleep(
                    min(self.retry.base_delay * (2**attempt), self.retry.max_delay)
                )
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                raise APIError(
                    f"API request failed with HTTP {status}",
                    status_code=status,
                    response=exc.response.text[:1000],
                ) from exc
        raise NetworkError("Request attempts exhausted")
