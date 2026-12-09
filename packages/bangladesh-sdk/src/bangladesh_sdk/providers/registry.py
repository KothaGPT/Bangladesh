# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Explicit provider registry; providers are never auto-discovered."""

from .base import DataProvider


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, DataProvider] = {}

    def register(self, provider: DataProvider, *, replace: bool = False) -> None:
        name = provider.name.strip().lower()
        if not name:
            raise ValueError("Provider name must not be empty")
        if name in self._providers and not replace:
            raise ValueError(f"Provider already registered: {name}")
        self._providers[name] = provider

    def get(self, name: str) -> DataProvider:
        try:
            return self._providers[name.lower()]
        except KeyError as exc:
            raise KeyError(f"Unknown provider: {name}") from exc

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._providers))
