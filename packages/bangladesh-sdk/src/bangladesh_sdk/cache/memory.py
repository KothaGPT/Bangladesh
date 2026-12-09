# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Small bounded in-memory TTL cache; values are process-local."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import json
import math
import threading
import time
from typing import Any


@dataclass(slots=True)
class _Entry:
    value: Any
    expires_at: float


class MemoryCache:
    """Thread-safe LRU cache with expiry and explicit size bounds."""

    def __init__(
        self,
        *,
        ttl: float = 30.0,
        max_entries: int = 256,
        max_value_bytes: int = 1_048_576,
    ) -> None:
        if (
            isinstance(ttl, bool)
            or not isinstance(ttl, (int, float))
            or not math.isfinite(ttl)
            or ttl < 0
        ):
            raise ValueError(
                "ttl must be a finite number greater than or equal to zero"
            )
        if (
            isinstance(max_entries, bool)
            or not isinstance(max_entries, int)
            or max_entries < 1
        ):
            raise ValueError("max_entries must be a positive integer")
        if (
            isinstance(max_value_bytes, bool)
            or not isinstance(max_value_bytes, int)
            or max_value_bytes < 1
        ):
            raise ValueError("max_value_bytes must be a positive integer")
        self.ttl = float(ttl)
        self.max_entries = max_entries
        self.max_value_bytes = max_value_bytes
        self._items: OrderedDict[str, _Entry] = OrderedDict()
        self._lock = threading.RLock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            if item.expires_at <= time.monotonic():
                self._items.pop(key, None)
                return None
            self._items.move_to_end(key)
            return item.value

    def set(self, key: str, value: Any) -> None:
        if not isinstance(key, str) or not key:
            raise ValueError("cache key must be a non-empty string")
        if self.ttl == 0:
            return
        try:
            encoded_size = len(
                json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode(
                    "utf-8"
                )
            )
        except (TypeError, ValueError, OverflowError, RecursionError):
            return
        if encoded_size > self.max_value_bytes:
            return
        with self._lock:
            self._items[key] = _Entry(value, time.monotonic() + self.ttl)
            self._items.move_to_end(key)
            while len(self._items) > self.max_entries:
                self._items.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

    def __len__(self) -> int:
        with self._lock:
            now = time.monotonic()
            expired = [
                key for key, item in self._items.items() if item.expires_at <= now
            ]
            for key in expired:
                self._items.pop(key, None)
            return len(self._items)
