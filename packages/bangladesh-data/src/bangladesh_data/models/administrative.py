"""Administrative area models shared across geographic levels."""

from .base import BangladeshModel
from .localized import LocalizedName


class AdministrativeArea(BangladeshModel):
    id: str
    code: str | None = None
    name: LocalizedName
    parent_id: str | None = None
    level: str


class Division(AdministrativeArea):
    level: str = "division"


class District(AdministrativeArea):
    level: str = "district"


class Upazila(AdministrativeArea):
    level: str = "upazila"


class Union(AdministrativeArea):
    level: str = "union"
