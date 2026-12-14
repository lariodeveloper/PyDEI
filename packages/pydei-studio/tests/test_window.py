"""Studio lifecycle shared by the two windows (final review of task 5)."""

import asyncio
from pathlib import Path
from types import SimpleNamespace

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
        async def set(self, key, value):
            saved[key] = value
            return True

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
    assert saved == {"pydei.theme": "dark"}


def test_set_theme_survives_missing_designer_and_prefs():
    import flet as ft

    studio = Studio(Path("."))
    studio.main_page = SimpleNamespace(theme=None, dark_theme=None, theme_mode=None)
    studio.main_page.update = lambda: None
    asyncio.run(studio.set_theme(ft.ThemeMode.LIGHT))
    assert studio.main_page.theme_mode == ft.ThemeMode.LIGHT


def test_saved_theme_gives_up_when_the_client_never_answers(monkeypatch):
    import flet as ft

    from pydei.studio import main_window

    class Silent:
        async def get(self, key):
            await asyncio.Event().wait()  # never answers

    monkeypatch.setattr(main_window.ft, "SharedPreferences", Silent)
    monkeypatch.setattr(main_window, "PREFS_TIMEOUT", 0.05)
    mode = asyncio.run(main_window._saved_theme(Studio(Path("."))))
    assert mode == ft.ThemeMode.SYSTEM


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
