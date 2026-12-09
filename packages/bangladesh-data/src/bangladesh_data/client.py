# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Public offline data access facade."""

from __future__ import annotations
from pathlib import Path
from functools import cached_property
from typing import TYPE_CHECKING, Any
from .config import DataConfig
from .constants import COUNTRY_CODE_ALPHA2, COUNTRY_CODE_ALPHA3
from .core.registry import DatasetRegistry
from .models.country import Country

if TYPE_CHECKING:
    from .domains.base import DomainView


class BangladeshData:
    """Access installed datasets without making network requests.

    Dataset-specific methods return empty lists when optional datasets have not
    been installed. Unknown explicit IDs raise :class:`DatasetNotFoundError`.
    """

    def __init__(
        self,
        language: str = "bn-BD",
        data_dir: str | Path | None = None,
        *,
        manifest_path: str | Path | None = None,
        verify_checksums: bool = True,
        max_file_bytes: int | None = None,
    ) -> None:
        self.config = DataConfig.from_env(
            language=language,
            data_dir=data_dir,
            manifest_path=manifest_path,
            max_file_bytes=max_file_bytes,
        )
        self.registry = DatasetRegistry(
            self.config.data_dir,
            manifest_path=self.config.manifest_path,
            verify_checksums=verify_checksums,
            max_file_bytes=self.config.max_file_bytes,
        )

    def country(self) -> Country:
        name = "বাংলাদেশ" if self.config.language in {"bn", "bn-BD"} else "Bangladesh"
        return Country(
            code=COUNTRY_CODE_ALPHA2,
            alpha3=COUNTRY_CODE_ALPHA3,
            name=name,
            locale=self.config.language,
        )

    def list_datasets(self) -> list[dict[str, Any]]:
        return self.registry.list()

    def domains(self) -> list[str]:
        return sorted(
            {
                entry["id"].split(".")[1]
                for entry in self.registry.list()
                if entry["id"].count(".") >= 2
            }
        )

    def domain(self, name: str) -> DomainView:
        from .domains.base import DomainView

        aliases = {"geo": "geography", "health": "healthcare"}
        return DomainView(self, aliases.get(name.lower(), name.lower()))

    def get_dataset_metadata(self, dataset_id: str) -> dict[str, Any]:
        return self.registry.get_metadata(dataset_id)

    def get_dataset(self, dataset_id: str) -> Any:
        return self.registry.load(dataset_id)

    def _optional_records(self, dataset_id: str) -> list[dict[str, Any]]:
        if not self.registry.contains(dataset_id):
            return []
        value = self.registry.load(dataset_id)
        if not isinstance(value, list):
            raise TypeError(
                f"Dataset {dataset_id!r} must contain a JSON array of records"
            )
        return value

    def get_divisions(self) -> list[dict[str, Any]]:
        return self._optional_records("bd.geography.divisions")

    def get_districts(self, division: str | None = None) -> list[dict[str, Any]]:
        records = self._optional_records("bd.geography.districts")
        return (
            records
            if division is None
            else [r for r in records if r.get("parent_id") == division]
        )

    def get_upazilas(self, district: str | None = None) -> list[dict[str, Any]]:
        records = self._optional_records("bd.geography.upazilas")
        return (
            records
            if district is None
            else [r for r in records if r.get("parent_id") == district]
        )

    @cached_property
    def geography(self):
        """Return typed convenience accessors for geography datasets."""
        from .domains.geography import GeographyView

        return GeographyView(self)

    @property
    def geo(self):
        """Alias for :attr:`geography`."""
        return self.geography

    @cached_property
    def postal(self):
        """Return postal reference-data accessors."""
        from .domains.postal import PostalView

        return PostalView(self)

    @cached_property
    def address(self):
        """Return address reference-data accessors."""
        from .domains.address import AddressView

        return AddressView(self)
