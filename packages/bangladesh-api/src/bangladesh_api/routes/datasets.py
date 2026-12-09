# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Read-only dataset and domain endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from bangladesh_data import BangladeshData, DatasetNotFoundError
from ..dependencies import get_data

router = APIRouter(prefix="/v1", tags=["datasets", "domains"])


def _page(records: list[Any], offset: int, limit: int) -> dict[str, Any]:
    return {
        "data": records[offset : offset + limit],
        "meta": {"total": len(records), "offset": offset, "limit": limit},
    }


@router.get("/datasets")
def datasets(
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    return _page(data.list_datasets(), offset, limit)


@router.get("/datasets/{dataset_id}/metadata")
def dataset_metadata(
    dataset_id: str, data: BangladeshData = Depends(get_data)
) -> dict[str, Any]:
    try:
        metadata = data.get_dataset_metadata(dataset_id)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail=f"Unknown dataset: {dataset_id}"
        ) from exc
    return {"data": metadata, "meta": {"dataset_id": dataset_id}}


@router.get("/datasets/{dataset_id}")
def dataset(
    dataset_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    try:
        value = data.get_dataset(dataset_id)
    except DatasetNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail=f"Unknown dataset: {dataset_id}"
        ) from exc
    if isinstance(value, list):
        return {
            "data": value[offset : offset + limit],
            "meta": {
                "dataset_id": dataset_id,
                "total": len(value),
                "offset": offset,
                "limit": limit,
            },
        }
    return {"data": value, "meta": {"dataset_id": dataset_id}}


@router.get("/domains/{domain}/datasets")
def domain_datasets(
    domain: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    try:
        items = data.domain(domain).datasets()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    page = _page(items, offset, limit)
    page["meta"]["domain"] = domain
    return page


@router.get("/domains/{domain}/{resource}")
def domain_dataset(
    domain: str,
    resource: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    field: str | None = Query(None, min_length=1, max_length=128),
    value_filter: str | None = Query(None, alias="value", max_length=512),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    if (field is None) != (value_filter is None):
        raise HTTPException(
            status_code=400,
            detail="field and value query parameters must be provided together",
        )
    try:
        value = data.domain(domain).get(resource)
    except (KeyError, ValueError) as exc:
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raise HTTPException(
            status_code=404, detail=f"Unknown dataset for domain {domain!r}: {resource}"
        ) from exc
    if isinstance(value, list):
        if field is not None:
            value = [
                record
                for record in value
                if isinstance(record, dict) and record.get(field) == value_filter
            ]
        return {
            "data": value[offset : offset + limit],
            "meta": {
                "domain": domain,
                "resource": resource,
                "total": len(value),
                "offset": offset,
                "limit": limit,
            },
        }
    return {"data": value, "meta": {"domain": domain, "resource": resource}}
