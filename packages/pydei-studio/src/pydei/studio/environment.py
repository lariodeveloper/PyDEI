"""Sets up the project's Python environment with uv (spec 2026-12-08-project-env). No Flet."""

import importlib.util
import shutil
import subprocess
from pathlib import Path

from pydei.designer import Project, is_runtime_dir, sync_command

_OUTPUT_LINES = 20


class UvNotFoundError(Exception):
    pass


class SyncError(Exception):
    def __init__(self, output: str) -> None:
        super().__init__(output)
        self.output = output


def find_runtime_dir() -> Path | None:
    """The pydei-runtime package folder of the workspace the Studio runs from, if any."""
    spec = importlib.util.find_spec("pydei.runtime")
    if spec is None or spec.origin is None:
        return None
    for folder in Path(spec.origin).resolve().parents:
        if is_runtime_dir(folder):
            return folder
    return None


def run_sync(project: Project, uv: str = "uv") -> None:
    """Run `uv sync` in the project (blocking). Raises UvNotFoundError or SyncError."""
    command = [uv, *sync_command(project)[1:]]
    try:
        result = subprocess.run(command, cwd=project.root, capture_output=True)
    except FileNotFoundError as exc:
        raise UvNotFoundError(uv) from exc
    if result.returncode != 0:
        lines = result.stderr.decode("utf-8", errors="replace").splitlines()
        raise SyncError("\n".join(lines[-_OUTPUT_LINES:]))


def recreate(project: Project, uv: str = "uv") -> None:
    """Delete the project's .venv and sync again."""
    shutil.rmtree(project.root / ".venv", ignore_errors=True)
    run_sync(project, uv)
