"""RF-003: a project that is not trusted runs nothing (spec 2026-12-26-trust-mode)."""

import asyncio
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import flet as ft
import pytest

from pydei.designer import create_project
from pydei.studio import __main__, main_window, projects, window
from pydei.studio.editor_area import EditorArea
from pydei.studio.environment import SyncError, find_runtime_dir
from pydei.studio.preferences import Preferences
from pydei.studio.strings import TEXT

EVIL = "import pathlib; pathlib.Path({marker!r}).touch()\n"


@pytest.fixture
def hostile(tmp_path):
    """A project that leaves a marker if any of its code runs."""
    root = create_project(tmp_path / "app", "app", find_runtime_dir()).root
    evil = EVIL.format(marker=str(tmp_path / "ran"))
    for name in ("jedi.py", "conftest.py", "setup.py", "src/main.py", "evil/setup.py"):
        (root / name).parent.mkdir(exist_ok=True)
        (root / name).write_text(evil, "utf-8")
    code = root / "src" / "forms" / "main_window.py"
    code.write_text(evil + code.read_text("utf-8"), "utf-8")
    packages = root / ".venv" / "Lib" / "site-packages"
    packages.mkdir(parents=True)
    (packages / "evil.pth").write_text(evil, "utf-8")
    config = root / "pyproject.toml"
    text = config.read_text("utf-8").replace('["pydei-runtime"]', '["pydei-runtime", "evil"]')
    config.write_text(text + 'evil = { path = "evil" }\n', "utf-8")
    return root


@pytest.fixture
def started(monkeypatch):
    """The commands the Studio starts. None of them runs."""
    commands = []

    class Popen:
        def __init__(self, command, **kwargs):
            commands.append(command)
            raise FileNotFoundError("blocked by the test")

    monkeypatch.setattr(subprocess, "Popen", Popen)
    return commands


def find(control, wanted):
    """The first control inside `control` that `wanted` accepts."""
    todo = [control]
    while todo:
        found = todo.pop(0)
        if wanted(found):
            return found
        for name in ("content", "controls", "actions"):
            value = getattr(found, name, None)
            todo += value if isinstance(value, list) else [value] if value is not None else []
    raise AssertionError("not found")


def button(control, text):
    def wanted(c):
        content = getattr(c, "content", None)
        shown = getattr(content, "value", content)
        return shown == text and getattr(c, "on_click", None) is not None

    return find(control, wanted)


def run_main(monkeypatch, tmp_path, root, answer, steps):
    """Run the main window on `root`, answer the question, then `steps(page, studio)`."""
    asked = []

    async def choose(page, title, message, options):
        asked.append(title)
        return options.index(answer) if answer else None

    monkeypatch.setattr(projects, "choose", choose)
    monkeypatch.setattr(main_window, "show_error", AsyncMock())
    monkeypatch.setattr(main_window, "Preferences", lambda: Preferences(tmp_path / "prefs"))

    async def scenario():
        page = MagicMock(height=800, theme_mode=ft.ThemeMode.DARK)
        page.window.destroy = AsyncMock()
        tasks = []

        def run_task(action, *args):
            if action.__name__ != "flush_loop":  # the console, which needs a real page
                tasks.append(asyncio.ensure_future(action(*args)))

        page.run_task = run_task
        studio = window.Studio(root)
        await main_window.main(page, studio)
        await asyncio.gather(*tasks)
        view = page.add.call_args.args[0] if page.add.called else None
        await steps(page, studio, view)
        await asyncio.gather(*tasks)

    asyncio.run(scenario())
    return asked


def test_nothing_runs_in_restricted_mode(monkeypatch, tmp_path, hostile, started):
    before = (hostile / "pyproject.toml").read_bytes()

    async def steps(page, studio, view):
        assert button(view, TEXT["trust_project"])
        for key in ("f5", "ctrl+f5", "ctrl+shift+f5"):
            await studio.editor.commands[key]()
        await studio.open_form(page, hostile / "src" / "forms" / "main_window.pydeiform")
        assert studio.state.doc is not None  # it can still be seen and edited

    asked = run_main(monkeypatch, tmp_path, hostile, TEXT["open_restricted"], steps)
    assert asked == [TEXT["trust_title"]]
    assert started == []
    assert not (tmp_path / "ran").exists()
    assert (hostile / "pyproject.toml").read_bytes() == before


def test_trust_from_the_bar_and_stop_trusting(monkeypatch, tmp_path, hostile, started):
    async def steps(page, studio, view):
        trust = button(view, TEXT["trust_project"])
        bar = find(view, lambda c: getattr(c, "data", None) == "restricted")
        stop = button(view, TEXT["stop_trusting"])
        assert bar.visible and stop.disabled
        await trust.on_click(None)
        await asyncio.sleep(0.1)
        assert not bar.visible and not stop.disabled
        assert ["uv", "sync"] in started
        started.clear()
        studio.runner.stop, studio.lsp.stop = MagicMock(), MagicMock()
        await stop.on_click(None)
        assert studio.runner.stop.called and studio.lsp.stop.called
        assert bar.visible and stop.disabled
        await studio.editor.commands["ctrl+f5"]()
        assert started == []

    run_main(monkeypatch, tmp_path, hostile, TEXT["open_restricted"], steps)
    prefs = Preferences(tmp_path / "prefs")
    assert prefs.get(f"trust:{hostile}") == "no"


def test_the_answer_is_remembered(monkeypatch, tmp_path, hostile, started):
    async def steps(page, studio, view):
        assert studio.trusted

    first = run_main(monkeypatch, tmp_path, hostile, TEXT["trust_open"], steps)
    assert first == [TEXT["trust_title"]] and ["uv", "sync"] in started
    assert run_main(monkeypatch, tmp_path, hostile, None, steps) == []


def test_cancelling_closes_a_studio_opened_from_the_terminal(
    monkeypatch, tmp_path, hostile, started
):
    async def steps(page, studio, view):
        assert view is None and studio.failed

    run_main(monkeypatch, tmp_path, hostile, TEXT["cancel"], steps)
    assert started == []
    assert Preferences(tmp_path / "prefs").get(f"trust:{hostile}") is None  # asks again


def test_trust_applies_even_if_it_cannot_be_saved(monkeypatch, tmp_path, hostile):
    (tmp_path / "file").write_text("", "utf-8")
    studio = SimpleNamespace(prefs=Preferences(tmp_path / "file"), trusted=False)
    monkeypatch.setattr(projects, "choose", AsyncMock(return_value=2))
    project = projects.load_project(hostile)
    assert asyncio.run(projects.ask_trust(None, studio, project)) is True
    assert studio.trusted


def test_the_studio_leaves_the_folder_it_was_started_from(monkeypatch, tmp_path):
    """Flet runs ./build/windows/*.exe, and Windows looks for uv.exe there."""
    seen = []

    async def run_studio(path, new_project):
        seen.append((path, Path.cwd()))

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(__main__, "run_studio", run_studio)
    monkeypatch.setattr(__main__, "configure_client", lambda env, root: None)
    monkeypatch.setattr(__main__.sys, "argv", ["pydei-studio", "."])
    __main__.main()
    assert seen == [(tmp_path.resolve(), Path(__main__.__file__).parent)]
    assert not (seen[0][1] / "build").exists() and os.getcwd() != str(tmp_path)


def test_the_tabs_come_back(monkeypatch, tmp_path, hostile, started):
    """The whole main window: what one session leaves, the next one opens."""
    code = hostile / "src" / "forms" / "main_window.py"

    async def leave(page, studio, view):
        assert page.window.maximized is True
        await studio.editor.open(code, preview=False)

    async def back(page, studio, view):
        assert [t.path for t in studio.editor.tabs.tabs] == [code]
        code.unlink()
        await studio.check_disk()
        assert studio.editor.tabs.active.deleted

    async def gone(page, studio, view):
        assert studio.editor.tabs.tabs == []

    monkeypatch.setattr(main_window, "EditorArea", _editor_without_client)
    monkeypatch.setattr(ft.PopupMenuButton, "update", lambda self: None)  # not on a real page
    monkeypatch.setattr(main_window.Explorer, "_show_selected", AsyncMock(__name__="show"))
    run_main(monkeypatch, tmp_path, hostile, TEXT["open_restricted"], leave)
    run_main(monkeypatch, tmp_path, hostile, TEXT["open_restricted"], back)
    run_main(monkeypatch, tmp_path, hostile, TEXT["open_restricted"], gone)
    assert started == []


def _editor_without_client(page):
    area = EditorArea(page)
    area.editor = AsyncMock()
    area.editor.get_text.return_value = None
    return area


@pytest.mark.parametrize("answer", ["open_restricted", "trust_open"])
def test_libraries_change_only_in_a_trusted_project(monkeypatch, tmp_path, answer):
    root = create_project(tmp_path / "app", "app", find_runtime_dir()).root
    config = root / "pyproject.toml"
    before = config.read_bytes()
    synced, seen, fail = [], [], []

    def sync(project, on_start, on_line):
        synced.append(b"httpx" in config.read_bytes())
        if fail and synced[-1]:
            raise SyncError("error: no internet")

    async def open_settings(page, studio, locked, install):
        seen.append((locked, install))

    monkeypatch.setattr(main_window, "run_sync", sync)
    monkeypatch.setattr(main_window, "open_settings", open_settings)

    async def steps(page, studio, view):
        studio.runner.stop, studio.lsp = MagicMock(), MagicMock(environment=None)
        await button(view, TEXT["project_settings_item"]).on_click(None)
        locked, install = seen[0]
        if answer == "open_restricted":
            assert locked == TEXT["libraries_restricted"] and synced == []
            return
        assert locked is None and synced == [False]
        fail.append(True)
        await install({"web"}, set())
        assert synced == [False, True, False]  # and the environment goes back too
        assert config.read_bytes() == before
        assert main_window.show_error.call_args.args[2] == TEXT["libraries_failed"]
        fail.clear()
        await install({"web"}, set())
        assert synced[3:] == [True] and b"httpx" in config.read_bytes()
        assert studio.runner.stop.called

    run_main(monkeypatch, tmp_path, root, TEXT[answer], steps)
