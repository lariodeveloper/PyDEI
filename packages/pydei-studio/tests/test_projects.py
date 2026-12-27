"""Opening and creating projects (spec 2026-12-26-start-screen)."""

import asyncio
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pydei.designer import create_project
from pydei.studio import projects, start_screen
from pydei.studio.__main__ import options
from pydei.studio.environment import find_runtime_dir, git_init
from pydei.studio.preferences import Preferences
from pydei.studio.start_screen import StartScreen


@pytest.fixture
def shown(monkeypatch):
    """The messages of the error dialogs."""
    texts = []

    async def show_error(page, title, message, icon=None):
        texts.append(message)

    monkeypatch.setattr(projects, "show_error", show_error)
    monkeypatch.setattr(projects, "show_message", lambda page, text: texts.append(text))
    return texts


@pytest.fixture
def project(tmp_path):
    return create_project(tmp_path / "app", "app", find_runtime_dir())


def studio(tmp_path):
    return SimpleNamespace(
        prefs=Preferences(tmp_path.parent / f"{tmp_path.name}-prefs"), trusted=False
    )


def screen(tmp_path, folder=None, has_git=True):
    """A start screen where the folder dialog answers `folder`."""
    page = SimpleNamespace(update=lambda: None)

    async def pick(title):
        await asyncio.sleep(0)
        return folder

    found = StartScreen(page, studio(tmp_path), has_git=has_git, pick=pick)
    return found


def test_options():
    assert options([]) == (None, False)
    assert options(["--new"]) == (None, True)
    assert options(["app"]) == (Path("app").resolve(), False)


def test_recent_projects(tmp_path):
    prefs = Preferences(tmp_path)
    assert projects.recent(prefs) == []
    for n in range(12):
        projects.remember(prefs, Path(f"C:/ação/{n}"))
    projects.remember(prefs, Path("C:/ação/5"))  # again: goes to the top, once
    names = [p.name for p in projects.recent(prefs)]
    assert names == ["5", "11", "10", "9", "8", "7", "6", "4", "3", "2"]
    projects.forget(prefs, Path("C:/ação/5"))
    assert projects.recent(prefs)[0].name == "11"


def test_find_shows_why_a_folder_does_not_open(tmp_path, project, shown):
    assert asyncio.run(projects.find(None, project.root)) == project
    assert shown == []
    assert asyncio.run(projects.find(None, tmp_path)) is None
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "pyproject.toml").write_text("[tool.pydei", "utf-8")
    assert asyncio.run(projects.find(None, tmp_path / "bad")) is None
    assert str(tmp_path) in shown[0] and "Invalid pyproject.toml" in shown[1]


@pytest.mark.skipif(shutil.which("git") is None, reason="needs git")
def test_create_with_and_without_git(tmp_path, shown):
    with_git = asyncio.run(projects.create(None, studio(tmp_path), tmp_path / "Meu App", git=True))
    without = asyncio.run(projects.create(None, studio(tmp_path), tmp_path / "other", git=False))
    assert with_git.name == "Meu-App" and shown == []
    assert (with_git.root / ".git").is_dir() and (with_git.root / ".gitignore").is_file()
    assert not (without.root / ".git").exists() and not (without.root / ".gitignore").exists()


def test_create_in_a_folder_with_files(tmp_path, shown):
    (tmp_path / "mine.txt").write_text("x", "utf-8")
    assert asyncio.run(projects.create(None, studio(tmp_path), tmp_path, git=True)) is None
    assert "not empty" in shown[0]
    assert [p.name for p in tmp_path.iterdir()] == ["mine.txt"]


def test_a_failed_git_init_keeps_the_project(tmp_path, shown, monkeypatch):
    monkeypatch.setattr(projects, "git_init", lambda root: "no permission")
    assert (
        asyncio.run(projects.create(None, studio(tmp_path), tmp_path / "app", git=True)) is not None
    )
    assert "no permission" in shown[0]


def test_git_init_says_what_failed(tmp_path):
    assert git_init(tmp_path, git="no-such-git") is not None
    assert git_init(tmp_path, git=sys.executable) is not None  # runs, and fails


def test_another_studio_gets_the_arguments(monkeypatch):
    started = []
    monkeypatch.setattr(projects.subprocess, "Popen", lambda command: started.append(command))
    projects.open_in_new_studio("--new")
    assert started == [[sys.executable, "-P", "-m", "pydei.studio", "--new"]]


def test_existing_project(tmp_path, project, shown, monkeypatch):
    monkeypatch.setattr(projects, "choose", AsyncMock(return_value=1))  # restricted

    async def scenario(folder):
        start = screen(tmp_path, folder)
        await start.existing()
        return start.chosen.result() if start.chosen.done() else None

    assert asyncio.run(scenario(project.root)) == project
    assert asyncio.run(scenario(None)) is None and shown == []  # cancelled
    assert asyncio.run(scenario(tmp_path)) is None and len(shown) == 1  # and the screen stays


def test_blank_project_once_even_with_two_clicks(tmp_path, shown):
    async def scenario():
        start = screen(tmp_path, tmp_path / "new", has_git=False)
        assert start.use_git.disabled and not start.use_git.value
        await asyncio.gather(start.blank(), start.blank())
        return start.chosen.result()

    assert asyncio.run(scenario()).root == tmp_path / "new"
    assert shown == [] and not (tmp_path / "new" / ".gitignore").exists()


def test_a_recent_project_that_is_gone_leaves_the_list(tmp_path, shown):
    async def scenario():
        start = screen(tmp_path)
        projects.remember(start.studio.prefs, tmp_path / "gone")
        await start.recent(tmp_path / "gone")
        return projects.recent(start.studio.prefs), start.chosen.done()

    assert asyncio.run(scenario()) == ([], False)
    assert len(shown) == 1


def test_cancelling_the_trust_question_keeps_the_recent_project(tmp_path, project, monkeypatch):
    monkeypatch.setattr(projects, "choose", AsyncMock(return_value=0))

    async def scenario():
        start = screen(tmp_path)
        projects.remember(start.studio.prefs, project.root)
        await start.recent(project.root)
        return projects.recent(start.studio.prefs), start.chosen.done()

    assert asyncio.run(scenario()) == ([project.root], False)


def test_a_created_project_is_trusted(tmp_path, shown):
    made = studio(tmp_path)
    project = asyncio.run(projects.create(None, made, tmp_path / "app", git=False))
    assert made.trusted and made.prefs.get(f"trust:{project.root}") == "yes"


def test_standard_project(tmp_path, shown):
    async def scenario():
        start = screen(tmp_path, tmp_path / "new")
        await start.standard()
        return start.chosen.result()

    root = asyncio.run(scenario()).root
    assert shown == [] and (root / "src" / "db" / "models" / "__init__.py").exists()


def test_custom_project_with_what_was_picked(tmp_path, shown):
    async def scenario():
        start = screen(tmp_path, tmp_path / "new")
        start.show_custom()
        start.pick_library("database", True)
        needed = start.libraries["folders"]
        assert needed.value and needed.disabled  # the database is kept in the app's folder
        assert not start.libraries["database"].disabled
        start.pick_library("database", False)
        assert not needed.value and not needed.disabled
        start.pick_library("spreadsheets", True)
        await start.custom()
        return start.chosen.result()

    root = asyncio.run(scenario()).root
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert shown == [] and "openpyxl" in text and "sqlalchemy" not in text
    assert not (root / "src" / "db").exists() and (root / "src" / "reports").exists()


def test_every_kind_of_project_is_on(tmp_path):
    async def scenario():
        start = screen(tmp_path)
        start.show_new()
        return [option.disabled for option in start.options]

    assert not any(asyncio.run(scenario()))
    assert start_screen.WHATS_NEW  # the release notes shown on the right
