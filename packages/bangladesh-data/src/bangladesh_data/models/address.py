"""Structured bilingual address model."""

from .base import BangladeshModel


class Address(BangladeshModel):
    country_code: str = "BD"
    division_id: str | None = None
    district_id: str | None = None
    upazila_id: str | None = None
    union_id: str | None = None
    locality: str | None = None
    street: str | None = None
    postal_code: str | None = None
    formatted_bn: str | None = None
    formatted_en: str | None = None
