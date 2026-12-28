"""Runs the user's app in a separate process and reads its output (spec 8.7). No Flet here."""

import importlib.util
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import IO

from .strings import TEXT

_JOIN_TIMEOUT = 2.0
CLOSE_GRACE = 5.0  # for the app to finish after its window was asked to close


def kill_tree(process: subprocess.Popen) -> None:
    """End the app and its children (the Flet desktop client is a child process)."""
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(process.pid)],
            capture_output=True,
            check=False,
        )
    else:
        os.killpg(process.pid, signal.SIGTERM)


def _ask_to_close(process: subprocess.Popen) -> bool:
    """Close the app's windows as their X does; False when it has none."""
    if sys.platform != "win32":
        return False
    # Without /F it only asks. stdout has a line for each window asked, whatever the language.
    command = ["taskkill", "/T", "/PID", str(process.pid)]
    return bool(subprocess.run(command, capture_output=True, check=False).stdout.strip())


def _debug_command(port: int) -> list[str]:
    """What goes between the app's Python and its script to run it under the Studio's debugpy."""
    folder = Path(importlib.util.find_spec("debugpy").origin).parent
    return [
        *(str(folder), "--listen", f"127.0.0.1:{port}", "--wait-for-client"),
        # Otherwise a Python child process waits forever for a debugger of its own.
        *("--configure-subProcess", "False"),
    ]


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class AppRunner:
    """Starts `python src/main.py`; output and exit reach the callbacks from reader threads.

    on_output(stream, line): stream is "stdout" or "stderr", line has no line ending.
    on_exit(code): the exit code, or None when the run was ended by stop().
    """

    def __init__(
        self,
        project_root: Path,
        python: Path,
        on_output: Callable[[str, str], None] = lambda stream, line: None,
        on_exit: Callable[[int | None], None] = lambda code: None,
    ) -> None:
        self.project_root = project_root
        self.python = python
        self.on_output = on_output
        self.on_exit = on_exit
        self._process: subprocess.Popen | None = None
        self.script = "src/main.py"  # what to run, from the project's folder
        self.args: list[str] = []
        self.env: dict[str, str] = {}  # more variables for the app
        self.folder: Path | None = None  # where it runs, when not in the project's folder
        self.debug_port: int | None = None  # where debugpy listens in a debug run
        self._run = 0
        self._stopped = False
        self._waiter: threading.Thread | None = None
        self._ending = threading.Lock()  # held while stop() finds out who ends the app
        self._closing: subprocess.Popen | None = None  # asked to close
        # an app paused by the debugger can't close by itself
        self.is_paused: Callable[[], bool] = lambda: False

    def start(self, debug: bool = False, module: Sequence[str] = ()) -> None:
        """Run the script; with `debug`, it waits for a client on `debug_port` (see Debugger).
        Or run a `module` and its arguments, without what is set for the script."""
        self.stop()
        self.debug_port = _free_port() if debug else None
        command = _debug_command(self.debug_port) if debug else []
        self._run += 1
        self._stopped = False
        env = {
            # FLET_VIEW_PATH points at PyDEI's own client; the app uses Flet's default one.
            **{k: v for k, v in os.environ.items() if k != "FLET_VIEW_PATH"},
            # os.environ has upper case names on Windows: "Path" must replace "PATH"
            **{
                k.upper() if sys.platform == "win32" else k: v
                for k, v in (() if module else self.env.items())
            },
            # The app belongs to the project's venv, not the Studio's (Flet installs into it).
            "VIRTUAL_ENV": str(self.python.parent.parent),
            "PYTHONUNBUFFERED": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYDEI_STUDIO": "1",
        }
        if debug:
            env["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"  # no debugpy warning in the console
        script = str(self.project_root / self.script) if self.folder else self.script
        what = ["-m", *module] if module else [*command, script, *self.args]
        try:
            self._process = subprocess.Popen(
                [str(self.python), *what],
                cwd=self.project_root if module else self.folder or self.project_root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                start_new_session=sys.platform != "win32",
            )
        except OSError as exc:
            self.on_output("stderr", TEXT["run_failed"].format(python=self.python, error=exc))
            return
        run, process = self._run, self._process
        readers = [
            threading.Thread(target=self._read, args=(run, "stdout", process.stdout), daemon=True),
            threading.Thread(target=self._read, args=(run, "stderr", process.stderr), daemon=True),
        ]
        for reader in readers:
            reader.start()
        self._waiter = threading.Thread(
            target=self._wait, args=(run, process, readers), daemon=True
        )
        self._waiter.start()

    def _read(self, run: int, stream: str, pipe: IO[bytes]) -> None:
        for raw in pipe:
            if run == self._run:
                self.on_output(stream, raw.decode("utf-8", errors="replace").rstrip("\r\n"))

    def _wait(self, run: int, process: subprocess.Popen, readers: list[threading.Thread]) -> None:
        for reader in readers:
            reader.join()
        code = process.wait()
        if run == self._run:
            with self._ending:
                stopped = self._stopped
            self.on_exit(None if stopped else code)

    def _close(self, process: subprocess.Popen) -> bool:
        """Let the app finish as when the user closes it; False when it has to be ended."""
        if self._closing is process or self.is_paused():  # a second Stop doesn't wait
            return False
        self._closing = process
        with self._ending:
            asked = self._stopped = _ask_to_close(process)
        if not asked:
            return False
        end = time.monotonic() + CLOSE_GRACE
        while process.poll() is None:
            if self.is_paused():
                return False
            if time.monotonic() > end:
                self.on_output("stderr", TEXT["app_ended"].format(seconds=round(CLOSE_GRACE)))
                return False
            time.sleep(0.05)
        return True

    def stop(self) -> None:
        """Close the app, or end it when it can't or won't close; takes up to CLOSE_GRACE."""
        if self.is_running():
            process = self._process
            if not self._close(process):
                with self._ending:
                    if process.poll() is None:  # else it ended by itself: keep its exit code
                        self._stopped = True
                        kill_tree(process)
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait()
        if self._waiter is not None:
            # Deliver the old run's last lines before anything of the next run.
            self._waiter.join(timeout=_JOIN_TIMEOUT)

    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None
