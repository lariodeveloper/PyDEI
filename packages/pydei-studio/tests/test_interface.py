"""The real windows. This moves the mouse, so it runs only when asked: PYDEI_UI_TESTS=1. The CI
has a job for it, with a longer limit because its machines are slow."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SLOWER = 5 if "CI" in os.environ else 1


@pytest.mark.slow
@pytest.mark.skipif("PYDEI_UI_TESTS" not in os.environ, reason="moves the mouse: PYDEI_UI_TESTS=1")
def test_open_a_project_and_drag_a_component(tmp_path):
    """RNF-002: a project with 20 forms in 3 s. RNF-003: 50 ms while dragging, 200 components."""
    folder = Path(os.environ.get("PYDEI_UI_SHOTS", tmp_path)).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    script = Path(__file__).with_name("interface_script.py")
    ran = subprocess.run(
        [sys.executable, script, folder], capture_output=True, text=True, timeout=90
    )
    lines = [line for line in ran.stdout.splitlines() if line.startswith("{")]
    assert lines, ran.stdout + ran.stderr
    found = json.loads(lines[-1])
    print(found)
    assert (found["added"], found["selected"]) == (1, "Label")
    assert found["opened"] <= 3 * SLOWER
    assert found["blocked"] <= 0.05 * SLOWER
