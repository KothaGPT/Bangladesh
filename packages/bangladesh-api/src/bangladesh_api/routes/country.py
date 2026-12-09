# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Country identity endpoint with explicit locale negotiation."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query, Request

from bangladesh_data import BangladeshData

from ..dependencies import get_data

router = APIRouter(prefix="/v1", tags=["country"])


def _negotiate_language(header: str | None) -> str:
    """Select the best supported language from an Accept-Language header."""
    if not header:
        return "bn-BD"
    candidates: list[tuple[float, int, str]] = []
    for position, item in enumerate(header.split(",")):
        parts = [part.strip() for part in item.split(";")]
        language = parts[0].lower()
        quality = 1.0
        for parameter in parts[1:]:
            if parameter.startswith("q="):
                try:
                    quality = float(parameter[2:])
                except ValueError:
                    quality = 0.0
                break
        if not 0.0 <= quality <= 1.0:
            quality = 0.0
        if language in {"bn", "bn-bd"}:
            candidates.append((quality, -position, "bn-BD"))
        elif language in {"en", "en-bd"}:
            candidates.append((quality, -position, "en-BD"))
        elif language == "*":
            candidates.append((quality, -position, "bn-BD"))
    supported = [candidate for candidate in candidates if candidate[0] > 0]
    if not supported:
        return "bn-BD"
    return max(supported)[2]


@router.get("/country")
def country(
    request: Request,
    language: str | None = Query(default=None, pattern="^(bn|bn-BD|en|en-BD)$"),
    data: BangladeshData = Depends(get_data),
) -> dict[str, Any]:
    chosen = language
    if chosen is None:
        chosen = _negotiate_language(request.headers.get("accept-language"))
    result = data.country().model_copy(
        update={
            "name": "বাংলাদেশ" if chosen in {"bn", "bn-BD"} else "Bangladesh",
            "locale": chosen,
        }
    )
    return {"data": result.model_dump(), "meta": {"language": chosen}}
