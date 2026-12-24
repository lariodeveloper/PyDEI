"""Sets up the project's Python environment with uv (spec 2026-12-08-project-env). No Flet."""

import importlib.util
import shutil
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from pydei.designer import Project, is_runtime_dir, sync_command

REMOVE_TIMEOUT = 5  # seconds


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


def run_sync(
    project: Project,
    uv: str = "uv",
    on_start: Callable[[subprocess.Popen], None] = lambda process: None,
) -> None:
    """Run `uv sync` in the project (blocking). Raises UvNotFoundError or SyncError.

    on_start receives the uv process, so the caller can kill it (closing the Studio).
    """
    if not project.root.is_dir():
        # Checked first: a missing cwd also raises FileNotFoundError on Windows.
        raise SyncError(f"project folder not found: {project.root}")
    command = [uv, *sync_command(project)[1:]]
    try:
        process = subprocess.Popen(
            command, cwd=project.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
    except FileNotFoundError as exc:
        raise UvNotFoundError(uv) from exc
    except OSError as exc:
        raise SyncError(str(exc)) from exc
    on_start(process)
    _, stderr = process.communicate()
    if process.returncode != 0:
        raise SyncError(stderr.decode("utf-8", errors="replace"))


def _remove(folder: Path) -> None:
    """Delete a folder for sure. On Windows a delete can stop halfway ("directory not empty")
    while a file just closed is still going away, and uv rejects what is left of a .venv."""
    deadline = time.monotonic() + REMOVE_TIMEOUT
    while folder.exists():
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        if time.monotonic() > deadline:
            raise SyncError(f"could not delete {folder}: it is in use by another program")
        time.sleep(0.2)


def recreate(
    project: Project,
    uv: str = "uv",
    on_start: Callable[[subprocess.Popen], None] = lambda process: None,
) -> None:
    """Delete the project's .venv and sync again. Raises SyncError when it can't be deleted."""
    _remove(project.root / ".venv")
    run_sync(project, uv, on_start)
