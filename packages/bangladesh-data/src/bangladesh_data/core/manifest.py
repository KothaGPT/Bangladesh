# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Runtime manifest validation."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from ..models.dataset import DatasetInfo


def validate_manifest(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["/: expected object"]
    datasets = manifest.get("datasets", [])
    if not isinstance(datasets, list):
        return ["/datasets: expected array"]
    seen: set[str] = set()
    for index, entry in enumerate(datasets):
        if not isinstance(entry, dict):
            errors.append(f"/datasets/{index}: expected object")
            continue
        try:
            DatasetInfo.model_validate(entry)
        except ValidationError as exc:
            for issue in exc.errors():
                location = "/".join(str(part) for part in issue["loc"])
                errors.append(f"/datasets/{index}/{location}: {issue['msg']}")
        dataset_id = entry.get("id")
        if isinstance(dataset_id, str):
            if dataset_id in seen:
                errors.append(
                    f"/datasets/{index}/id: duplicate dataset ID {dataset_id!r}"
                )
            seen.add(dataset_id)
    return errors
