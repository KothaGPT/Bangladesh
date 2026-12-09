# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

from fastapi import APIRouter, Depends
from ..dependencies import get_data
from bangladesh_data import BangladeshData

router = APIRouter(tags=["system"])


@router.get("/healthz")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/readyz")
def ready(data: BangladeshData = Depends(get_data)) -> dict[str, str]:
    data.list_datasets()
    return {"status": "ready"}
