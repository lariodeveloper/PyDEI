"""Position and size of the windows between sessions (spec 2026-12-26-session-explorer)."""

from types import SimpleNamespace

import flet as ft
import pytest

from pydei.studio import window_place
from pydei.studio.preferences import Preferences
from pydei.studio.window_place import remember, restore

EVENT = ft.WindowEventType


def _window(left=None, top=None, width=None, height=None, maximized=False, minimized=False):
    return SimpleNamespace(
        left=left, top=top, width=width, height=height, maximized=maximized, minimized=minimized
    )


def _place(window):
    return window.left, window.top, window.width, window.height, window.maximized


@pytest.fixture
def prefs(tmp_path, monkeypatch):
    monkeypatch.setattr(window_place, "_on_a_monitor", lambda left, top, width: left > -1000)
    return Preferences(tmp_path)


def test_first_time(prefs):
    main, designer = _window(), _window()
    restore(main, prefs, "main")
    restore(designer, prefs, "designer")
    # with a position: without one, the client undoes the maximizing
    assert main.maximized and None not in _place(main)
    assert _place(designer) == (None, None, None, None, False)  # Windows chooses


def test_comes_back_as_it_was(prefs):
    remember(_window(10, 20, 900, 600), prefs, "main", EVENT.MOVED)
    window = _window()
    restore(window, prefs, "main")
    assert _place(window) == (10, 20, 900, 600, False)
    restore(other := _window(), prefs, "designer")
    assert other.width is None


def test_maximized_keeps_the_size_from_before(prefs):
    remember(_window(10, 20, 900, 600), prefs, "designer", EVENT.RESIZED)
    remember(_window(-7, -7, 1550, 830, maximized=True), prefs, "designer", EVENT.MAXIMIZE)
    window = _window()
    restore(window, prefs, "designer")
    assert _place(window) == (10, 20, 900, 600, True)


def test_minimized_and_other_events_are_not_kept(prefs):
    remember(_window(10, 20, 900, 600), prefs, "main", EVENT.MOVED)
    remember(_window(-32000, -32000, 160, 30, minimized=True), prefs, "main", EVENT.MOVED)
    remember(_window(1, 2, 300, 400), prefs, "main", EVENT.BLUR)
    window = _window()
    restore(window, prefs, "main")
    assert _place(window) == (10, 20, 900, 600, False)


def test_monitor_that_is_gone(prefs):
    remember(_window(-3000, 20, 900, 600), prefs, "main", EVENT.MOVED)
    remember(_window(-3000, 20, 900, 600), prefs, "designer", EVENT.MOVED)
    main, designer = _window(), _window()
    restore(main, prefs, "main")
    restore(designer, prefs, "designer")
    assert main.left > -1000 and main.maximized
    assert designer.left is None


@pytest.mark.parametrize(
    "text", ["", "{", "[]", "[1, 2, 3, 4]", '["a", 2, 3, 4, true]', "[1, 2, 0, 4, true]", "5"]
)
def test_damaged_preference(prefs, text):
    prefs.set("window:main", text)
    window = _window()
    restore(window, prefs, "main")
    assert window.maximized and window.width > 100


def test_monitors():
    assert window_place._on_a_monitor(100, 100, 900)
    assert not window_place._on_a_monitor(-90000, 100, 900)
