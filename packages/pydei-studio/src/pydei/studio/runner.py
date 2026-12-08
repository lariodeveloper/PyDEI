"""Runs the user's app in a separate process (spec 8.7). No Flet here."""

import os
import signal
import subprocess
import sys
from pathlib import Path


def _kill_tree(process: subprocess.Popen) -> None:
    """End the app and its children (the Flet desktop client is a child process)."""
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(process.pid)],
            capture_output=True,
            check=False,
        )
    else:
        os.killpg(process.pid, signal.SIGTERM)


class AppRunner:
    def __init__(self, project_root: Path, python: Path) -> None:
        self.project_root = project_root
        self.python = python
        self._process: subprocess.Popen | None = None

    def start(self) -> None:
        self.stop()
        self._process = subprocess.Popen(
            [str(self.python), "src/main.py"],
            cwd=self.project_root,
            # The app belongs to the project's venv, not the Studio's (Flet installs into it).
            env={**os.environ, "VIRTUAL_ENV": str(self.python.parent.parent)},
            start_new_session=sys.platform != "win32",
        )

    def stop(self) -> None:
        if not self.is_running():
            return
        _kill_tree(self._process)
        try:
            self._process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()

    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None
