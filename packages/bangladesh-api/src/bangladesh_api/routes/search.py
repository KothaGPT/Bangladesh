# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Search dataset metadata by Bengali or English terms."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from bangladesh_data import BangladeshData
from ..dependencies import get_data
from ..search import search_metadata

router = APIRouter(prefix="/v1", tags=["search"])


@router.get("/search")
def search(
    q: str = Query(..., min_length=1, max_length=200),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    matches = search_metadata(data.list_datasets(), q, limit=None)
    return {
        "data": matches[offset : offset + limit],
        "meta": {"query": q, "total": len(matches), "offset": offset, "limit": limit},
    }
