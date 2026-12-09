# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Bounded, allowlisted HTTPS source downloads with atomic writes."""

from __future__ import annotations

import hashlib
import math
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

import httpx

_SHA256 = re.compile(r"^[a-f0-9]{64}$", re.ASCII)


def download_source(
    url: str,
    destination: str | Path,
    *,
    allowed_hosts: set[str],
    max_bytes: int = 50_000_000,
    timeout: float = 20.0,
    expected_sha256: str | None = None,
    transport: httpx.BaseTransport | None = None,
) -> Path:
    """Download only from an explicit HTTPS host allowlist and verify bounds.

    Redirects are disabled so the final host cannot escape the configured
    allowlist. DNS and egress policy should additionally be controlled by the
    deployment environment when this function is used in a service. ``transport``
    is exposed for deterministic tests and controlled in-process transports.
    """
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("timeout must be a finite positive number")
    if expected_sha256 is not None and not _SHA256.fullmatch(expected_sha256):
        raise ValueError(
            "expected_sha256 must be a 64-character lowercase SHA-256 digest"
        )
    if not isinstance(url, str) or any(
        ord(char) < 0x20 or ord(char) == 0x7F for char in url
    ):
        raise ValueError("url must be a valid HTTPS URL")
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Source URL contains an invalid port") from exc
    host = (parsed.hostname or "").lower()
    if (
        parsed.scheme != "https"
        or not host
        or parsed.username
        or parsed.password
        or parsed.fragment
        or any(char.isspace() for char in url)
        or port not in {None, 443}
    ):
        raise ValueError(
            "Source downloads require an absolute HTTPS URL on the default port without credentials or fragments"
        )
    normalized = {item.lower() for item in allowed_hosts if isinstance(item, str)}
    if host not in normalized:
        raise ValueError(f"Host {host!r} is not in the explicit source allowlist")

    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".download", dir=target.parent
    )
    digest = hashlib.sha256()
    written = 0
    try:
        with os.fdopen(descriptor, "wb") as output:
            with httpx.Client(
                transport=transport,
                timeout=float(timeout),
                follow_redirects=False,
                headers={"User-Agent": "Bangladesh-Data-Importer/0.1"},
            ) as client:
                with client.stream("GET", url) as response:
                    response.raise_for_status()
                    length = response.headers.get("content-length")
                    if length is not None:
                        try:
                            declared_length = int(length)
                        except ValueError as exc:
                            raise ValueError(
                                "Source returned an invalid Content-Length header"
                            ) from exc
                        if declared_length < 0 or declared_length > max_bytes:
                            raise ValueError(
                                "Source exceeds configured download size limit"
                            )
                    for chunk in response.iter_bytes():
                        written += len(chunk)
                        if written > max_bytes:
                            raise ValueError(
                                "Source exceeds configured download size limit"
                            )
                        digest.update(chunk)
                        output.write(chunk)
            output.flush()
            os.fsync(output.fileno())
        actual = digest.hexdigest()
        if expected_sha256 and actual != expected_sha256:
            raise ValueError(
                f"SHA-256 mismatch: expected {expected_sha256}, received {actual}"
            )
        os.replace(temporary_name, target)
        return target
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise
