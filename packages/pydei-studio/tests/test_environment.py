import shutil
import subprocess

import pytest

from pydei.designer import Project, create_project, is_runtime_dir, venv_python
from pydei.studio.environment import (
    SyncError,
    UvNotFoundError,
    find_runtime_dir,
    recreate,
    run_sync,
)

needs_uv = pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")


def test_find_runtime_dir():
    folder = find_runtime_dir()
    assert folder is not None
    assert folder.parts[-2:] == ("packages", "pydei-runtime")
    assert is_runtime_dir(folder)


def test_run_sync_uv_missing(tmp_path):
    with pytest.raises(UvNotFoundError):
        run_sync(Project(tmp_path, "x", tmp_path / "f"), uv="uv-does-not-exist-xyz")


@needs_uv
def test_run_sync_failure_reports_stderr_tail(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project\n", encoding="utf-8")
    with pytest.raises(SyncError) as info:
        run_sync(Project(tmp_path, "x", tmp_path / "f"))
    lines = info.value.output.splitlines()
    assert 0 < len(lines) <= 20


@pytest.mark.slow
@needs_uv
def test_sync_creates_working_venv(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())

    def imports_runtime() -> bool:
        python = venv_python(project.root)
        return subprocess.run([python, "-c", "import pydei.runtime, flet_desktop"]).returncode == 0

    run_sync(project)
    assert imports_runtime()
    recreate(project)
    assert imports_runtime()
