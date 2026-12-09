# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Source registry loading and validation; source approval remains manual."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlsplit

_SOURCE_ID = re.compile(r"^[a-z][a-z0-9._-]{0,127}$", re.ASCII)
_LICENSE_STATUS = {"approved", "restricted", "pending_review", "not_redistributable"}
DEFAULT_MAX_REGISTRY_BYTES = 4_194_304


def _safe_load_unique_yaml(raw: bytes, source_path: Path) -> Any:
    """Load safe YAML and reject duplicate mapping keys."""
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("Install PyYAML to read source registry files") from exc

    class UniqueKeyLoader(yaml.SafeLoader):
        pass

    def construct_mapping(loader: Any, node: Any, deep: bool = False) -> dict[Any, Any]:
        mapping: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            try:
                duplicate = key in mapping
            except TypeError as exc:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    "found an unhashable mapping key",
                    key_node.start_mark,
                ) from exc
            if duplicate:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping",
                    node.start_mark,
                    f"found duplicate key {key!r}",
                    key_node.start_mark,
                )
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping

    UniqueKeyLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping
    )
    try:
        return yaml.load(raw.decode("utf-8"), Loader=UniqueKeyLoader)
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ValueError(f"Cannot parse source registry {source_path}: {exc}") from exc


@dataclass(frozen=True, slots=True)
class Source:
    id: str
    name: str
    url: str | None = None
    license_status: str = "pending_review"
    license_id: str | None = None


class SourceRegistry:
    """Immutable, validated index of named data sources."""

    def __init__(self, sources: list[Source]) -> None:
        index: dict[str, Source] = {}
        for source in sources:
            if source.id in index:
                raise ValueError(f"Duplicate source ID: {source.id}")
            index[source.id] = source
        self._sources = index

    @classmethod
    def from_file(
        cls, path: str | Path, *, max_bytes: int = DEFAULT_MAX_REGISTRY_BYTES
    ) -> "SourceRegistry":
        if (
            isinstance(max_bytes, bool)
            or not isinstance(max_bytes, int)
            or max_bytes < 1
        ):
            raise ValueError("max_bytes must be a positive integer")
        source_path = Path(path)
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        try:
            with source_path.open("rb") as stream:
                raw = stream.read(max_bytes + 1)
            if len(raw) > max_bytes:
                raise ValueError(
                    f"Source registry exceeds configured limit of {max_bytes} bytes"
                )
            document = _safe_load_unique_yaml(raw, source_path)
        except (OSError, ValueError, RuntimeError) as exc:
            raise ValueError(
                f"Cannot read source registry {source_path}: {exc}"
            ) from exc

        if not isinstance(document, dict) or not isinstance(
            document.get("sources"), list
        ):
            raise ValueError("Source registry must contain a sources list")
        version = document.get("version", 1)
        if version != 1:
            raise ValueError(f"Unsupported source registry version: {version!r}")

        sources: list[Source] = []
        for index, item in enumerate(document["sources"]):
            if not isinstance(item, dict):
                raise ValueError(f"sources[{index}] must be an object")

            source_id = item.get("id")
            name = item.get("name")
            if not isinstance(source_id, str) or not _SOURCE_ID.fullmatch(source_id):
                raise ValueError(
                    f"sources[{index}].id must be a lowercase ASCII source identifier"
                )
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"sources[{index}].name is required")

            url = item.get("url")
            if url is not None:
                if not isinstance(url, str) or any(
                    ord(char) < 0x20 or ord(char) == 0x7F for char in url
                ):
                    raise ValueError(f"sources[{index}].url must be a valid URL string")
                try:
                    parsed = urlsplit(url)
                    port = parsed.port
                except ValueError as exc:
                    detail = str(exc).lower()
                    reason = (
                        "has an invalid port" if "port" in detail else "is malformed"
                    )
                    raise ValueError(f"sources[{index}].url {reason}") from exc
                if (
                    parsed.scheme not in {"http", "https"}
                    or not parsed.hostname
                    or parsed.username
                    or parsed.password
                    or parsed.fragment
                    or any(char.isspace() for char in url)
                ):
                    raise ValueError(
                        f"sources[{index}].url must be an absolute HTTP(S) URL without credentials or fragments"
                    )
                if port is not None and not 1 <= port <= 65535:
                    raise ValueError(f"sources[{index}].url port is out of range")

            license_info: Any = item.get("license") or {}
            if not isinstance(license_info, dict):
                raise ValueError(f"sources[{index}].license must be an object")
            status = license_info.get("status", "pending_review")
            if status not in _LICENSE_STATUS:
                raise ValueError(f"sources[{index}].license.status is invalid")
            license_id = license_info.get("spdx_id")
            if license_id is not None and (
                not isinstance(license_id, str)
                or not license_id.strip()
                or len(license_id) > 128
            ):
                raise ValueError(
                    f"sources[{index}].license.spdx_id must be a non-empty string"
                )
            if status == "approved" and not license_id:
                raise ValueError(
                    f"sources[{index}]: approved source license requires spdx_id"
                )

            sources.append(Source(source_id, name.strip(), url, status, license_id))
        return cls(sources)

    def get(self, source_id: str) -> Source:
        try:
            return self._sources[source_id]
        except KeyError as exc:
            raise KeyError(f"Unknown source: {source_id}") from exc

    def list(self) -> tuple[Source, ...]:
        return tuple(self._sources[key] for key in sorted(self._sources))
