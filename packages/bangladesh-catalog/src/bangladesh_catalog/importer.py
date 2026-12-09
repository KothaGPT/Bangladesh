# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Create a review-gated dataset from a local source extract."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from typing import Any

from bangladesh_data.core.resolver import DatasetId
from .ingestion import parse_source
from .validation import validate_dataset_tree


def _count_records(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, list):
        return len(value)
    if isinstance(value, dict) and value.get("type") == "FeatureCollection":
        features = value.get("features")
        if not isinstance(features, list):
            raise ValueError("GeoJSON FeatureCollection features must be an array")
        return len(features)
    return 1


def create_dataset_from_file(
    source: str | Path,
    dataset_root: str | Path,
    *,
    dataset_id: str,
    name_en: str,
    name_bn: str | None = None,
    source_name: str | None = None,
    source_url: str | None = None,
    source_format: str | None = None,
    max_input_bytes: int = 536_870_912,
) -> Path:
    """Stage a local extract as an unverified, non-redistributable dataset.

    This helper deliberately never marks imported data as verified and never
    grants redistribution permission. A human must review source terms and
    update dataset metadata before release.
    """
    parsed_id = DatasetId.parse(dataset_id)
    if not isinstance(name_en, str) or not name_en.strip():
        raise ValueError("name_en must be a non-empty string")
    if name_bn is not None and not isinstance(name_bn, str):
        raise TypeError("name_bn must be a string or None")
    if source_url is not None:
        if not isinstance(source_url, str):
            raise TypeError("source_url must be a string or None")
        parsed_url = urlsplit(source_url)
        if (
            parsed_url.scheme not in {"http", "https"}
            or not parsed_url.hostname
            or parsed_url.username
            or parsed_url.password
            or parsed_url.fragment
            or any(char.isspace() for char in source_url)
        ):
            raise ValueError(
                "source_url must be an absolute HTTP(S) URL without credentials or fragments"
            )
        try:
            port = parsed_url.port
        except ValueError as exc:
            raise ValueError("source_url contains an invalid port") from exc
        if port is not None and not 1 <= port <= 65535:
            raise ValueError("source_url port is out of range")
    source_path = Path(source).expanduser().resolve(strict=True)
    if not source_path.is_file():
        raise ValueError(f"Source must be a regular file: {source_path}")
    records = parse_source(source_path, source_format, max_bytes=max_input_bytes)
    count = _count_records(records)

    root = Path(dataset_root).expanduser().resolve()
    target = root / parsed_id.domain / Path(*parsed_id.resource.split("."))
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Dataset destination already exists: {target}")

    staging = Path(tempfile.mkdtemp(prefix=f".{target.name}.", dir=target.parent))
    try:
        payload_path = staging / "records.json"
        payload = (
            json.dumps(records, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        ).encode("utf-8")
        payload_path.write_bytes(payload)
        retrieved_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        source_entry: dict[str, Any] = {
            "name": source_name or f"Local import: {source_path.name}",
            "url": source_url,
            "retrieved_at": retrieved_at,
        }
        metadata = {
            "id": str(parsed_id),
            "name": {"en": name_en.strip(), **({"bn": name_bn} if name_bn else {})},
            "domain": parsed_id.domain,
            "version": "1.0.0",
            "status": "unverified",
            "provenance": {
                "sources": [source_entry],
                "retrieved_at": retrieved_at,
                "verification_notes": "Imported from a local file; source authority and redistribution rights have not been reviewed.",
            },
            "license": {"status": "pending_review"},
            "primary_file": "records.json",
            "files": [
                {
                    "path": "records.json",
                    "format": "json",
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "records": count,
                    "canonical": True,
                }
            ],
        }
        (staging / "dataset.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        validation_errors = validate_dataset_tree(staging)
        if validation_errors:
            raise ValueError(
                "Imported dataset failed validation:\n" + "\n".join(validation_errors)
            )
        os.rename(staging, target)
        return target
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
