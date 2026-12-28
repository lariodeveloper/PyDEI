"""Studio lifecycle shared by the two windows (final review of task 5)."""

import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest

from pydei.studio import window
from pydei.studio.window import Studio


def _page(log: list, name: str, fail: bool = False):
    async def destroy():
        log.append(name)
        if fail:
            raise RuntimeError("Session closed")

    return SimpleNamespace(window=SimpleNamespace(destroy=destroy))


def test_close_destroys_main_window_even_if_designer_is_gone():
    studio, log = Studio(Path(".")), []
    studio.designer_page = _page(log, "designer", fail=True)
    studio.main_page = _page(log, "main")
    asyncio.run(studio.close())
    assert log == ["designer", "main"]


def test_close_before_ready_releases_the_designer():
    async def scenario():
        studio = Studio(Path("."))
        await studio.close()
        return studio.ready.is_set(), studio.failed

    assert asyncio.run(scenario()) == (True, True)


def test_set_theme_restyles_both_windows_and_saves():
    import flet as ft

    from pydei.studio.theme import DARK

    saved = {}

    class Prefs:
        def set(self, key, value):
            saved[key] = value

    def page():
        p = SimpleNamespace(theme=None, dark_theme=None, theme_mode=None, updates=0)
        p.update = lambda: setattr(p, "updates", p.updates + 1)
        return p

    studio = Studio(Path("."))
    studio.main_page, studio.designer_page = page(), page()
    studio.editor = SimpleNamespace(editor=SimpleNamespace(dark=False))
    studio.prefs = Prefs()
    asyncio.run(studio.set_theme(ft.ThemeMode.DARK))
    assert studio.theme_mode == ft.ThemeMode.DARK
    for p in (studio.main_page, studio.designer_page):
        assert p.theme_mode == ft.ThemeMode.DARK and p.updates == 1
        assert p.dark_theme.color_scheme.surface == DARK.canvas
    assert studio.editor.editor.dark is True
    assert saved == {"theme": "dark"}


def test_set_theme_survives_missing_designer_and_prefs():
    import flet as ft

    studio = Studio(Path("."))
    studio.main_page = SimpleNamespace(theme=None, dark_theme=None, theme_mode=None)
    studio.main_page.update = lambda: None
    asyncio.run(studio.set_theme(ft.ThemeMode.LIGHT))
    assert studio.main_page.theme_mode == ft.ThemeMode.LIGHT


def test_close_stops_language_server():
    stopped: list = []
    studio = Studio(Path("."))
    studio.lsp = SimpleNamespace(stop=lambda: stopped.append(True))
    asyncio.run(studio.close())
    assert stopped == [True]


def test_environment_stamp_changes_with_the_lock_file(tmp_path):
    import os

    from pydei.studio import main_window

    (tmp_path / "uv.lock").write_text("a", encoding="utf-8")
    before = main_window._environment_stamp(tmp_path)
    assert before == main_window._environment_stamp(tmp_path)
    os.utime(tmp_path / "uv.lock", ns=(1, 1))
    assert main_window._environment_stamp(tmp_path) != before


def test_must_stop_before_sync():
    from pydei.studio import main_window

    assert not main_window.must_stop_before_sync(None, (1, 2, 3))
    assert not main_window.must_stop_before_sync((1, 2, 3), (1, 2, 9))  # only the venv was touched
    assert main_window.must_stop_before_sync((1, 2, 3), (5, 2, 3))  # pyproject.toml changed
    assert main_window.must_stop_before_sync(
        (1, 2, 3), (1, None, 3)
    )  # uv.lock changed or went away


def test_failed_sync_restarts_with_a_stamp_that_forces_the_next_stop():
    """Review Important 1: after a failed sync the next sync must still stop the server."""
    from pydei.studio import main_window

    now = (5, 6, 7)
    assert main_window.restart_stamp(now, synced=True) == now
    assert main_window.must_stop_before_sync(main_window.restart_stamp(now, synced=False), now)


def _studio_with_form(monkeypatch, choice, save=lambda: None, dirty=True):
    """A Studio with a form open and the user's answer to the dialog; returns what was asked."""
    asked: list = []

    async def choose(page, title, message, options):
        asked.append((message, options))
        return choice

    monkeypatch.setattr(window, "choose", choose)
    studio = Studio(Path("."))
    studio.state = SimpleNamespace(
        dirty=dirty, form_path=Path("main_window.pydeiform"), doc=object(), save=save
    )
    return studio, asked


@pytest.mark.parametrize(
    "choice, proceeds, saves", [(0, True, 1), (1, True, 0), (2, False, 0), (None, False, 0)]
)
def test_can_discard_asks_what_to_do(monkeypatch, choice, proceeds, saves):
    saved: list = []
    studio, asked = _studio_with_form(monkeypatch, choice, lambda: saved.append(True))
    assert asyncio.run(studio.can_discard(None)) is proceeds
    assert len(saved) == saves
    message, options = asked[0]
    assert "main_window.pydeiform" in message
    assert options == ["Save", "Don't Save", "Cancel"]


def test_can_discard_clean_form_does_not_ask(monkeypatch):
    studio, asked = _studio_with_form(monkeypatch, 2, dirty=False)
    assert asyncio.run(studio.can_discard(None)) is True
    assert asked == []


@pytest.mark.parametrize("question", ["can_discard", "can_close"])
def test_stays_when_saving_the_form_fails(monkeypatch, question):
    errors: list = []

    async def show_error(page, title, message):
        errors.append(message)

    def save():
        raise PermissionError("read-only disk")

    monkeypatch.setattr(window, "show_error", show_error)
    studio, _ = _studio_with_form(monkeypatch, 0, save)
    assert asyncio.run(getattr(studio, question)(None)) is False
    assert errors == ["read-only disk"]


@pytest.mark.parametrize("mode, follows", [("SYSTEM", True), ("DARK", False)])
def test_system_theme_change(mode, follows):
    import flet as ft

    studio, logos = Studio(Path(".")), []
    studio.theme_mode = ft.ThemeMode[mode]
    studio.main_page = SimpleNamespace(
        theme_mode=studio.theme_mode,
        platform_brightness=ft.Brightness.DARK,
        update=lambda: None,
    )
    studio.editor = SimpleNamespace(editor=SimpleNamespace(dark=None))
    studio.on_theme = lambda: logos.append(True)
    studio.system_theme_changed()
    assert studio.editor.editor.dark is (True if follows else None)
    assert logos == ([True] if follows else [])


def test_event_before_the_main_window_is_ready_says_so():
    shown = []
    studio = Studio(Path("."))
    studio.designer_page = SimpleNamespace(show_dialog=shown.append)
    asyncio.run(studio.open_event_method("id", "on_click", "on_x_click", False))
    assert "still starting" in shown[0].content.value


@pytest.mark.parametrize("failed, windows", [(False, ["main", "designer"]), (True, ["main"])])
def test_the_designer_window_opens_only_with_a_project(monkeypatch, failed, windows):
    from pydei.studio import designer_window, main_window

    opened = []

    async def main(page, studio):
        await asyncio.sleep(0.01)
        opened.append("main")
        studio.failed = failed
        studio.ready.set()

    async def designer(page, studio):
        opened.append("designer")

    async def run_async(app):
        await app(None)

    monkeypatch.setattr(main_window, "main", main)
    monkeypatch.setattr(designer_window, "main", designer)
    monkeypatch.setattr(window.ft, "run_async", run_async)
    asyncio.run(window.run_studio(None))
    assert opened == windows


def test_a_designer_window_that_opens_while_the_studio_closes_goes_away():
    from pydei.studio import designer_window

    log: list = []
    studio = Studio(None)
    studio.closing = True
    asyncio.run(designer_window.main(_page(log, "designer"), studio))
    assert log == ["designer"]


@pytest.mark.parametrize("created", [True, False])
def test_the_designer_says_what_was_done_with_the_event(monkeypatch, created):
    async def open_event_method(*args):
        return created

    async def nothing():
        pass

    monkeypatch.setattr(window, "open_event_method", open_event_method)
    shown = []
    studio = Studio(Path("."))
    studio.editor = object()
    studio.sync = SimpleNamespace(refresh=nothing)
    studio.state = SimpleNamespace(form_path=Path("login.pydeiform"))
    studio.designer_page = SimpleNamespace(show_dialog=shown.append)
    studio.main_page = SimpleNamespace(window=SimpleNamespace(to_front=nothing))
    assert asyncio.run(studio.open_event_method("id", "on_click", "go", False))
    text = "Created go in login.py" if created else "go is in login.py"
    assert shown[0].content.value == text
