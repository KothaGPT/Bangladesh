"""Government and public organization reference model."""

from .base import BangladeshModel
from .localized import LocalizedName


class Organization(BangladeshModel):
    id: str
    name: LocalizedName
    organization_type: str | None = None
    parent_id: str | None = None
    website: str | None = None
