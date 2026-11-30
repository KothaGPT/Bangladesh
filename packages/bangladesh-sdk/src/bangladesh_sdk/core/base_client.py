"""Shared validation for same-origin SDK resource paths."""

from .request import RequestOptions


def validate_request_path(path: str) -> str:
    return RequestOptions(method="GET", path=path).path
