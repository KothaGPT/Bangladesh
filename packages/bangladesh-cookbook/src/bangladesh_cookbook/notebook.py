# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

"""Execute cookbook Jupyter notebooks through nbclient.

Notebook execution is optional: install ``bangladesh-cookbook[notebook]``.
"""

from __future__ import annotations

from pathlib import Path


class NotebookError(RuntimeError):
    """Raised when a notebook cannot be executed."""


def notebook_available() -> bool:
    """Return True when nbclient/nbformat are importable."""
    try:
        import nbclient  # noqa: F401
        import nbformat  # noqa: F401
    except ImportError:
        return False
    return True


def execute_notebook(
    notebook_path: str | Path,
    *,
    cwd: str | Path | None = None,
    timeout: int = 600,
) -> Path:
    """Execute ``build.ipynb`` in place and return its path.

    ``cwd`` becomes the notebook's working directory so relative paths in
    cells resolve against the recipe directory.
    """
    path = Path(notebook_path).resolve()
    if not path.is_file():
        raise NotebookError(f"Notebook not found: {path}")
    if not notebook_available():
        raise NotebookError(
            "Notebook execution requires the optional dependencies: "
            "install bangladesh-cookbook[notebook] "
            "(uv sync --group cookbook)"
        )
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError

    workdir = Path(cwd).resolve() if cwd else path.parent
    try:
        notebook = nbformat.read(path, as_version=4)
    except Exception as exc:  # noqa: BLE001
        raise NotebookError(f"Cannot read notebook {path}: {exc}") from exc
    client = NotebookClient(
        notebook,
        timeout=timeout,
        kernel_name="python3",
        resources={"metadata": {"path": str(workdir)}},
    )
    try:
        client.execute()
    except CellExecutionError as exc:
        raise NotebookError(f"Notebook execution failed: {exc}") from exc
    nbformat.write(notebook, path)
    return path
