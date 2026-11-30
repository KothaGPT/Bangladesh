"""English search normalization helpers."""

import unicodedata


def normalize_english(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold().strip()
