# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Validated data package configuration."""

from __future__ import annotations
from dataclasses import dataclass
import os
from pathlib import Path
from .constants import DEFAULT_LOCALE, SUPPORTED_LOCALES


@dataclass(frozen=True, slots=True)
class DataConfig:
    language: str = DEFAULT_LOCALE
    data_dir: Path | None = None
    manifest_path: Path | None = None
    verify_checksums: bool = True
    max_file_bytes: int | None = 536_870_912

    def __post_init__(self) -> None:
        if self.language not in SUPPORTED_LOCALES and self.language not in {"bn", "en"}:
            raise ValueError(
                f"Unsupported language {self.language!r}; use {', '.join(SUPPORTED_LOCALES)}"
            )
        if not isinstance(self.verify_checksums, bool):
            raise ValueError("verify_checksums must be a boolean")
        if self.data_dir is not None:
            object.__setattr__(
                self, "data_dir", Path(self.data_dir).expanduser().resolve()
            )
        if self.manifest_path is not None:
            object.__setattr__(
                self, "manifest_path", Path(self.manifest_path).expanduser().resolve()
            )
        if self.manifest_path is not None and self.data_dir is None:
            raise ValueError(
                "manifest_path requires data_dir so relative dataset paths can be resolved"
            )
        if self.max_file_bytes is not None and (
            isinstance(self.max_file_bytes, bool)
            or not isinstance(self.max_file_bytes, int)
            or self.max_file_bytes < 1
        ):
            raise ValueError("max_file_bytes must be a positive integer or None")

    @classmethod
    def from_env(
        cls,
        *,
        language: str = DEFAULT_LOCALE,
        data_dir: str | Path | None = None,
        manifest_path: str | Path | None = None,
        max_file_bytes: int | None = None,
    ) -> "DataConfig":
        data_root = data_dir or os.getenv("BANGLADESH_DATA_DIR")
        manifest = manifest_path or os.getenv("BANGLADESH_DATA_MANIFEST")
        configured_limit = max_file_bytes
        if configured_limit is None and os.getenv("BANGLADESH_MAX_FILE_BYTES"):
            try:
                configured_limit = int(os.environ["BANGLADESH_MAX_FILE_BYTES"])
            except ValueError as exc:
                raise ValueError(
                    "BANGLADESH_MAX_FILE_BYTES must be an integer"
                ) from exc
        return cls(
            language=language,
            data_dir=Path(data_root) if data_root else None,
            manifest_path=Path(manifest) if manifest else None,
            max_file_bytes=configured_limit
            if configured_limit is not None
            else 536_870_912,
        )
