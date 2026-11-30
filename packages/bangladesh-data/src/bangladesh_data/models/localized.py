"""Bilingual names; source spellings are preserved verbatim."""

from pydantic import Field
from .base import BangladeshModel


class LocalizedName(BangladeshModel):
    en: str = Field(min_length=1)
    bn: str | None = None

    def resolve(self, language: str = "bn-BD") -> str:
        if language in {"bn", "bn-BD"}:
            return self.bn or self.en
        return self.en
