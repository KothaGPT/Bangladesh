"""FastAPI dependencies."""

from typing import cast

from fastapi import Request
from bangladesh_data import BangladeshData


def get_data(request: Request) -> BangladeshData:
    return cast(BangladeshData, request.app.state.data)
