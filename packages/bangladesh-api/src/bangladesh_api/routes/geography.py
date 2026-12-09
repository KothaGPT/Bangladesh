# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Geography endpoints backed by installed datasets."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from bangladesh_data import BangladeshData

from ..dependencies import get_data

router = APIRouter(prefix="/v1", tags=["geography"])


def _page(records: list[dict[str, Any]], offset: int, limit: int) -> dict[str, Any]:
    return {
        "data": records[offset : offset + limit],
        "meta": {"total": len(records), "offset": offset, "limit": limit},
    }


@router.get("/divisions")
def divisions(
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    return _page(data.get_divisions(), offset, limit)


@router.get("/districts")
def districts(
    division: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    return _page(data.get_districts(division), offset, limit)


@router.get("/upazilas")
def upazilas(
    district: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    return _page(data.get_upazilas(district), offset, limit)
