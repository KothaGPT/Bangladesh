# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Typed and constrained dataset manifest entry."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..core.resolver import DatasetId


class DatasetInfo(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)

    id: str = Field(min_length=1)
    path: str = Field(min_length=1)
    format: Literal["json", "yaml", "csv", "geojson", "parquet"] = "json"
    version: str = Field(default="1.0.0", pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    status: Literal[
        "development", "unverified", "reviewed", "verified", "deprecated", "archived"
    ] = "unverified"
    sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    records: int | None = Field(default=None, ge=0)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        DatasetId.parse(value)
        return value

    @field_validator("path")
    @classmethod
    def validate_path_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("path must not be blank")
        return value

    @model_validator(mode="after")
    def verified_entries_require_checksums(self) -> "DatasetInfo":
        if self.status == "verified" and self.sha256 is None:
            raise ValueError("verified dataset manifest entries require sha256")
        return self
