# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Atomic destination replacement helpers used by exporters."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def atomic_destination(destination: str | Path) -> Iterator[tuple[Path, Path]]:
    """Yield (target, temporary) paths and replace target after successful writing."""
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        yield target, temporary
        # fsync requires a writable descriptor on Windows; "rb" fails there.
        with temporary.open("r+b") as stream:
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
