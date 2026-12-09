# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Request ID, rate-limit, and optional API-key middleware."""

from __future__ import annotations
import math
import secrets
import time
from collections.abc import Callable
from uuid import uuid4
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = str(uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Optional in-process fixed-window rate limiter.

    This is defense-in-depth only: counters live in a single process, so they
    do not coordinate across replicas and reset on restart. Production
    deployments must still enforce distributed rate limits at the
    gateway/reverse proxy.
    """

    def __init__(
        self,
        app,
        *,
        requests: int,
        window_seconds: float,
        max_keys: int = 10_000,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if isinstance(requests, bool) or not isinstance(requests, int) or requests < 1:
            raise ValueError("requests must be a positive integer")
        if (
            isinstance(window_seconds, bool)
            or not isinstance(window_seconds, (int, float))
            or window_seconds <= 0
        ):
            raise ValueError("window_seconds must be a positive number")
        if isinstance(max_keys, bool) or not isinstance(max_keys, int) or max_keys < 1:
            raise ValueError("max_keys must be a positive integer")
        super().__init__(app)
        self._requests = requests
        self._window = float(window_seconds)
        self._max_keys = max_keys
        self._clock = clock
        self._windows: dict[str, tuple[float, int]] = {}

    def _client_key(self, request: Request) -> str:
        if request.client is not None and request.client.host:
            return request.client.host
        return "unknown"

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        now = self._clock()
        key = self._client_key(request)
        reset_at, count = self._windows.get(key, (now + self._window, 0))
        if now >= reset_at:
            reset_at, count = now + self._window, 0
        count += 1
        if len(self._windows) >= self._max_keys and key not in self._windows:
            # Bound memory: drop expired windows, then fail open rather than
            # rejecting legitimate new clients under key churn.
            expired = [k for k, (start, _) in self._windows.items() if now >= start]
            for stale in expired:
                del self._windows[stale]
            if len(self._windows) >= self._max_keys:
                return await call_next(request)
        self._windows[key] = (reset_at, count)
        if count > self._requests:
            retry_after = max(1, math.ceil(reset_at - now))
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded"},
                headers={"Retry-After": str(retry_after)},
            )
        return await call_next(request)


class APIKeyMiddleware(BaseHTTPMiddleware):
    """Protect versioned data routes when an operator configures a key."""

    def __init__(self, app, api_key: str) -> None:
        super().__init__(app)
        self._api_key = api_key

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        if request.url.path.startswith("/v1/"):
            supplied = request.headers.get("X-API-Key", "")
            if not secrets.compare_digest(
                supplied.encode("utf-8"), self._api_key.encode("utf-8")
            ):
                return JSONResponse(
                    status_code=401, content={"detail": "Invalid or missing API key"}
                )
        return await call_next(request)
