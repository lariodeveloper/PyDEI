"""Sets up the project's Python environment with uv (spec 2026-12-08-project-env). No Flet."""

import importlib.util
import json
import os
import re
import shutil
import subprocess
import time
from collections.abc import Callable, Iterable
from pathlib import Path

from pydei.designer import Project, is_runtime_dir, library_commands, sync_command

REMOVE_TIMEOUT = 5  # seconds
_NOTHING_NEW = ("Resolved ", "Checked ", "Audited ")  # all uv says when nothing changed
MIN_PYTHON = (3, 12)  # requires-python of pydei-runtime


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


def installed_pythons(uv: str = "uv") -> list[str]:
    """The Python versions uv finds that PyDEI supports, as "3.14", newest first."""
    command = [uv, "python", "list", "--only-installed", "--output-format", "json"]
    try:
        output = subprocess.run(command, capture_output=True, timeout=30).stdout
        found = json.loads(output)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return []
    versions = {
        (python["version_parts"]["major"], python["version_parts"]["minor"])
        for python in found
        if python["implementation"] == "cpython" and python["variant"] == "default"
    }
    supported = sorted((v for v in versions if v >= MIN_PYTHON), reverse=True)
    return [f"{major}.{minor}" for major, minor in supported]


def venv_version(root: Path) -> str | None:
    """The Python of the project's .venv, as "3.14"; None before there is one."""
    try:
        text = (root / ".venv" / "pyvenv.cfg").read_text(encoding="utf-8")
    except OSError:
        return None
    found = re.search(r"^version_info\s*=\s*(\d+\.\d+)", text, re.MULTILINE)
    return found[1] if found else None


def git_init(root: Path, git: str = "git") -> str | None:
    """Start a repository in `root`; the error if it fails."""
    try:
        done = subprocess.run([git, "init"], cwd=root, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc)
    if done.returncode == 0:
        return None
    return done.stderr.decode("utf-8", "replace").strip() or f"exit code {done.returncode}"


def _uv_env() -> dict[str, str]:
    # the Studio's own: uv would sync the first instead of the project's .venv, and warn about
    # the second on every run
    ours = ("UV_PROJECT_ENVIRONMENT", "VIRTUAL_ENV")
    return {k: v for k, v in os.environ.items() if k not in ours}


def edit_libraries(
    root: Path, add: Iterable[str], remove: Iterable[str], uv: str = "uv"
) -> Callable[[], None]:
    """Change the libraries (keys of LIBRARIES) in pyproject.toml; `run_sync` installs them.
    Returns what puts pyproject.toml and uv.lock back. After an error they are already back.
    Raises UvNotFoundError or SyncError."""
    config, lock = root / "pyproject.toml", root / "uv.lock"
    before = {path: path.read_bytes() if path.exists() else None for path in (config, lock)}

    written = before[config]

    def undo() -> None:
        if config.read_bytes() != written:  # changed by the user since then
            return
        for path, data in before.items():
            if data is None:
                path.unlink(missing_ok=True)
            elif path.read_bytes() != data:
                path.write_bytes(data)

    try:
        for command in library_commands(root, add, remove):
            done = subprocess.run(
                [uv, *command[1:]], cwd=root, env=_uv_env(), capture_output=True, timeout=60
            )
            written = config.read_bytes()
            if done.returncode != 0:
                raise SyncError(done.stderr.decode("utf-8", "replace"))
        old, new = before[config], config.read_bytes()
        if b"\r\n" in old:  # uv writes \n, and no BOM
            new = new.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if old.startswith(b"\xef\xbb\xbf"):
            new = b"\xef\xbb\xbf" + new.removeprefix(b"\xef\xbb\xbf")
        config.write_bytes(new)
        written = new
    except FileNotFoundError as exc:
        undo()
        raise UvNotFoundError(uv) from exc
    except (OSError, subprocess.TimeoutExpired) as exc:
        undo()
        raise SyncError(str(exc)) from exc
    except SyncError:
        undo()
        raise
    return undo


def run_sync(
    project: Project,
    uv: str = "uv",
    on_start: Callable[[subprocess.Popen], None] = lambda process: None,
    on_line: Callable[[str], None] | None = None,
) -> None:
    """Run `uv sync` in the project (blocking). Raises UvNotFoundError or SyncError.

    on_start receives the uv process, so the caller can kill it (closing the Studio).
    on_line receives what uv does, line by line, but not its error: that goes in the SyncError.
    """
    if not project.root.is_dir():
        # Checked first: a missing cwd also raises FileNotFoundError on Windows.
        raise SyncError(f"project folder not found: {project.root}")
    command = [uv, *sync_command(project)[1:]]
    try:
        process = subprocess.Popen(
            command,
            cwd=project.root,
            env=_uv_env(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        raise UvNotFoundError(uv) from exc
    except OSError as exc:
        raise SyncError(str(exc)) from exc
    on_start(process)
    output = []
    with process:
        for line in process.stderr:
            if on_line is None or output or line.lstrip().startswith(("error", "\u00d7")):
                output.append(line)
            elif not line.startswith(_NOTHING_NEW):
                on_line(line.rstrip())
    if process.returncode != 0:
        raise SyncError("".join(output))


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
    on_line: Callable[[str], None] | None = None,
) -> None:
    """Delete the project's .venv and sync again. Raises SyncError when it can't be deleted."""
    _remove(project.root / ".venv")
    run_sync(project, uv, on_start, on_line)
