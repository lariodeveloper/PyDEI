"""RNF-006: the app window appears within 5 s of Run (not counting uv sync)."""

import os
import sys
import time
from pathlib import Path

import pytest

from pydei.designer import venv_python
from pydei.studio.runner import AppRunner

HELLO = next(p / "examples" / "hello" for p in Path(__file__).parents if (p / "examples").is_dir())
LIMIT = 5.0


@pytest.mark.slow
@pytest.mark.skipif(sys.platform != "win32", reason="FindWindowW is Windows only")
@pytest.mark.skipif("CI" in os.environ, reason="no proof the window opens on the CI runner")
@pytest.mark.skipif(not (HELLO / ".venv").is_dir(), reason="run `uv sync` in examples/hello first")
def test_app_window_appears_within_limit():
    import ctypes

    find = ctypes.windll.user32.FindWindowW
    runner = AppRunner(HELLO, venv_python(HELLO))
    start = time.monotonic()
    runner.start()
    try:
        while not find(None, "Main Window"):
            assert time.monotonic() - start < 15, "window never appeared"
            time.sleep(0.05)
        elapsed = time.monotonic() - start
    finally:
        runner.stop()
    print(f"app window appeared in {elapsed:.2f} s")
    assert elapsed <= LIMIT, f"took {elapsed:.2f} s"
