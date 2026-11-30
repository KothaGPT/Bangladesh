"""Postal code model."""

from .base import BangladeshModel


class PostalCode(BangladeshModel):
    code: str
    post_office_bn: str | None = None
    post_office_en: str | None = None
    district_id: str | None = None
    upazila_id: str | None = None
