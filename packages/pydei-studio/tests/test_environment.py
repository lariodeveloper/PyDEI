import json
import shutil
import subprocess
from types import SimpleNamespace

import pytest

from pydei.designer import LIBRARIES, Project, create_project, is_runtime_dir, venv_python
from pydei.studio import environment
from pydei.studio.environment import (
    SyncError,
    UvNotFoundError,
    find_runtime_dir,
    installed_pythons,
    recreate,
    run_sync,
    venv_version,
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


_MODEL = """\
from sqlalchemy.orm import Mapped, mapped_column

from db.base import Base


class Customer(Base):
    __tablename__ = "customer"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
"""
_USE = """\
from db.connection import Session, upgrade
from db.models.customer import Customer
import alembic, cryptography, httpx, keyring, openpyxl, PIL, platformdirs, reportlab, sqlalchemy

upgrade()
with Session.begin() as session:
    session.add(Customer(name="Ana"))
with Session() as session:
    print(session.get(Customer, 1).name)
"""


@pytest.mark.slow
@needs_uv
def test_standard_project_works_and_takes_a_first_table(tmp_path, monkeypatch):
    """What its README says, with the database in a folder of the test."""
    monkeypatch.setenv("WIN_PD_OVERRIDE_LOCAL_APPDATA", str(tmp_path / "data"))
    root = tmp_path / "50% app"  # a % is special in Alembic's settings
    project = create_project(root, "app", find_runtime_dir(), libraries=LIBRARIES)
    monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "another"))
    lines = []
    run_sync(project, on_line=lines.append)
    assert not any("VIRTUAL_ENV" in line for line in lines), lines
    assert any("sqlalchemy" in line for line in lines)
    python = venv_python(root)

    def run(*args: str, ok: bool = True) -> str:
        done = subprocess.run([python, *args], cwd=root, capture_output=True, text=True)
        assert (done.returncode == 0) is ok, done.stdout + done.stderr
        return done.stdout

    run("-m", "pytest", "-q", "-W", "error")
    (root / "src" / "db" / "models" / "customer.py").write_text(_MODEL, encoding="utf-8")
    run("-m", "pytest", "-q", ok=False)  # a model with no migration
    run("-m", "alembic", "upgrade", "head")
    run("-m", "alembic", "revision", "--autogenerate", "-m", "create customer")
    run("-m", "pytest", "-q", "-W", "error")
    (root / "src" / "use.py").write_text(_USE, encoding="utf-8")
    assert run("src/use.py").strip() == "Ana"
    assert (tmp_path / "data" / "app" / "app.db").is_file()


@pytest.mark.slow
@needs_uv
@pytest.mark.parametrize("chosen", [[], ["database"], ["passwords", "tests"]])
def test_custom_project_installs_and_starts(tmp_path, monkeypatch, chosen):
    monkeypatch.setenv("WIN_PD_OVERRIDE_LOCAL_APPDATA", str(tmp_path / "data"))
    project = create_project(tmp_path / "app", "app", find_runtime_dir(), libraries=chosen)
    run_sync(project)
    code = "import main; getattr(main, 'upgrade', int)()"  # all main.py does before the window
    python = venv_python(project.root)
    subprocess.run([python, "-c", code], cwd=project.root / "src", check=True)
    assert (tmp_path / "data" / "app" / "app.db").exists() is ("database" in chosen)
    if "tests" in chosen:
        subprocess.run([python, "-m", "pytest", "-q"], cwd=project.root, check=True)


@needs_uv
def test_progress_and_error_do_not_repeat_each_other(tmp_path):
    text = '[project]\nname = "x"\nversion = "0"\ndependencies = ["./no such thing"]\n'
    (tmp_path / "pyproject.toml").write_text(text, encoding="utf-8")
    lines = []
    with pytest.raises(SyncError) as info:
        run_sync(Project(tmp_path, "x", tmp_path / "f"), on_line=lines.append)
    assert info.value.output.startswith("error")
    assert not any(line in info.value.output for line in lines)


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


def test_installed_pythons_filters_and_sorts(monkeypatch):
    def python(version, implementation="cpython", variant="default"):
        major, minor, patch = map(int, version.split("."))
        parts = {"major": major, "minor": minor, "patch": patch}
        return {
            "version_parts": parts,
            "implementation": implementation,
            "variant": variant,
        }

    found = [
        python("3.9.1"),
        python("3.12.4"),
        python("3.14.1"),
        python("3.14.0"),
        python("3.13.0", "pypy"),
        python("3.15.0", variant="freethreaded"),
    ]
    output = SimpleNamespace(stdout=json.dumps(found).encode())
    monkeypatch.setattr(environment.subprocess, "run", lambda *a, **k: output)
    assert installed_pythons() == ["3.14", "3.12"]


def test_installed_pythons_without_uv():
    assert installed_pythons("uv-does-not-exist-xyz") == []


def test_venv_version(tmp_path):
    assert venv_version(tmp_path) is None
    (tmp_path / ".venv").mkdir()
    cfg = tmp_path / ".venv" / "pyvenv.cfg"
    cfg.write_text("home = x\nversion_info = 3.12.4\n", encoding="utf-8")
    assert venv_version(tmp_path) == "3.12"
    cfg.write_text("home = x\n", encoding="utf-8")
    assert venv_version(tmp_path) is None


def test_sync_ignores_another_environment_of_the_machine(tmp_path, monkeypatch):
    seen = {}

    def popen(command, **options):
        seen.update(options)
        raise OSError("stop here")

    monkeypatch.setenv("UV_PROJECT_ENVIRONMENT", str(tmp_path / "other"))
    monkeypatch.setenv("UV_CACHE_DIR", "kept")
    monkeypatch.setattr(environment.subprocess, "Popen", popen)
    with pytest.raises(SyncError):
        run_sync(Project(tmp_path, "x", tmp_path / "f"))
    assert "UV_PROJECT_ENVIRONMENT" not in seen["env"]
    assert seen["env"]["UV_CACHE_DIR"] == "kept"


@pytest.fixture
def small(tmp_path):
    text = '\ufeff[project]\r\nname = "x"\r\nversion = "0"\r\ndependencies = ["httpx"]\r\n'
    (tmp_path / "pyproject.toml").write_bytes(text.encode("utf-8"))
    (tmp_path / "uv.lock").write_bytes(b"lock")
    return tmp_path


@needs_uv
def test_edit_libraries_and_undo(small):
    config = small / "pyproject.toml"
    before = config.read_bytes()
    undo = environment.edit_libraries(small, {"spreadsheets"}, {"web"})
    text = config.read_bytes().decode("utf-8")
    assert "openpyxl>=3.1" in text and "httpx" not in text
    assert text.startswith("\ufeff[project]\r\n") and "\n" not in text.replace("\r\n", "")
    (small / "uv.lock").write_bytes(b"other")
    undo()
    assert config.read_bytes() == before and (small / "uv.lock").read_bytes() == b"lock"


@needs_uv
def test_undo_keeps_what_the_user_wrote_meanwhile(small):
    undo = environment.edit_libraries(small, {"spreadsheets"}, set())
    (small / "pyproject.toml").write_text("mine", "utf-8")
    undo()
    assert (small / "pyproject.toml").read_text("utf-8") == "mine"


def test_edit_libraries_failure_changes_nothing(small, monkeypatch):
    before = (small / "pyproject.toml").read_bytes()
    with pytest.raises(UvNotFoundError):
        environment.edit_libraries(small, {"web", "pdf"}, set(), uv="uv-does-not-exist-xyz")

    def run(command, **kwargs):  # the first command works and the second fails
        (small / "pyproject.toml").write_text(command[1], "utf-8")
        return SimpleNamespace(returncode=int(command[1] == "add"), stderr=b"no\xff")

    monkeypatch.setattr(environment.subprocess, "run", run)
    with pytest.raises(SyncError, match="no"):
        environment.edit_libraries(small, {"pdf"}, {"web"})
    assert (small / "pyproject.toml").read_bytes() == before
