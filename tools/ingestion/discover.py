from pathlib import Path


def discover(root: str | Path = "datasets") -> list[Path]:
    return sorted(Path(root).rglob("dataset.json"))
