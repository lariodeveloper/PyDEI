import shutil
import subprocess

import pytest

from pydei.designer import Project, create_project, is_runtime_dir, venv_python
from pydei.studio import environment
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


def test_missing_project_folder_is_sync_error(tmp_path):
    with pytest.raises(SyncError):
        run_sync(Project(tmp_path / "gone", "x", tmp_path / "f"))


@needs_uv
def test_run_sync_failure_reports_full_stderr(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project\n", encoding="utf-8")
    with pytest.raises(SyncError) as info:
        run_sync(Project(tmp_path, "x", tmp_path / "f"))
    assert info.value.output.strip()


@needs_uv
def test_on_start_receives_process(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project\n", encoding="utf-8")
    seen = []
    with pytest.raises(SyncError):
        run_sync(Project(tmp_path, "x", tmp_path / "f"), on_start=seen.append)
    assert len(seen) == 1
    assert seen[0].poll() is not None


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


def _with_venv(tmp_path, monkeypatch):
    """A project with a .venv, and the list of what the sync found in its place."""
    synced: list = []
    (tmp_path / ".venv" / "Lib").mkdir(parents=True)
    monkeypatch.setattr(
        environment, "run_sync", lambda *args: synced.append((tmp_path / ".venv").exists())
    )
    return Project(tmp_path, "x", tmp_path / "f"), synced


def test_recreate_retries_a_partial_delete(tmp_path, monkeypatch):
    """On Windows a delete can stop halfway ("directory not empty"); uv rejects the remains."""
    project, synced = _with_venv(tmp_path, monkeypatch)
    real, calls = shutil.rmtree, []

    def rmtree(path, ignore_errors=False):
        calls.append(path)
        if len(calls) > 1:
            real(path, ignore_errors)

    monkeypatch.setattr(environment.shutil, "rmtree", rmtree)
    recreate(project)
    assert len(calls) == 2 and synced == [False]


def test_recreate_gives_up_when_the_folder_stays(tmp_path, monkeypatch):
    project, synced = _with_venv(tmp_path, monkeypatch)
    monkeypatch.setattr(environment, "REMOVE_TIMEOUT", 0.3, raising=False)
    monkeypatch.setattr(environment.shutil, "rmtree", lambda path, ignore_errors=False: None)
    with pytest.raises(SyncError, match="in use"):
        recreate(project)
    assert synced == []
