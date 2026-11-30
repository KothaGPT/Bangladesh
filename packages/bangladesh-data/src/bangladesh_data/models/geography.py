"""Geographic coordinate and boundary models."""

from pydantic import Field
from .base import BangladeshModel


class Coordinates(BangladeshModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    crs: str = "EPSG:4326"
