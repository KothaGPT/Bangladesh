"""Bengali-specific text normalization helpers."""

from .normalize import normalize_text


def normalize_bengali(value: str) -> str:
    return normalize_text(value)
