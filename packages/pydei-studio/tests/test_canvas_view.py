"""Zoom, pan and theme of the canvas (spec 2026-12-26-canvas-look)."""

import asyncio
import inspect
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.studio import canvas_view
from pydei.studio.canvas_view import MARGIN, CanvasView
from pydei.studio.designer_window import ZOOM_KEYS
from pydei.studio.preferences import Preferences


class Viewer:
    """The matrix of Flutter: a pan is in the units of the content."""

    def __init__(self):
        self.scale, self.translation_x, self.translation_y = 1.0, 0.0, 0.0

    async def get_transform(self):
        return self

    async def zoom(self, factor):
        self.scale *= factor

    async def pan(self, dx, dy):
        self.translation_x += dx * self.scale
        self.translation_y += dy * self.scale


@pytest.fixture
def view(monkeypatch):
    monkeypatch.setattr(ft.Control, "update", lambda self: None)
    view = CanvasView()
    view.viewer = Viewer()
    asyncio.run(view.on_view_size(SimpleNamespace(width=1000, height=800)))
    return view


def under(view, x, y):
    v = view.viewer
    return (
        pytest.approx((x - v.translation_x) / v.scale),
        pytest.approx((y - v.translation_y) / v.scale),
    )


def test_zoom_keeps_the_point_under_the_mouse(view):
    before = under(view, 300, 200)
    asyncio.run(view.zoom_to(2, (300, 200)))
    assert (view.scale, view.viewer.scale) == (2, 2)
    assert under(view, 300, 200) == before
    asyncio.run(view.zoom_to(99))
    assert view.scale == 4
    asyncio.run(view.zoom_to(0.01))
    assert view.scale == 0.25


def test_steps(view):
    seen = []
    for scale, way in ((1, 1), (1.1, 1), (1.1, -1), (4, 1), (0.25, -1)):
        view.scale = view.viewer.scale = scale
        asyncio.run(view.step(way))
        seen.append(view.scale)
    assert seen == [1.25, 1.25, 1, 4, 0.25]


def test_a_new_form_is_centered_and_fits(view):
    asyncio.run(view.on_frame_size(SimpleNamespace(width=400, height=300)))
    assert view.scale == 1  # never larger than it is
    assert view.viewer.translation_x + MARGIN == pytest.approx(300)
    asyncio.run(view.on_frame_size(SimpleNamespace(width=2000, height=300)))
    assert view.scale == 1  # the same form: only the button fits it
    view.fresh = True
    asyncio.run(view.on_frame_size(SimpleNamespace(width=2000, height=300)))
    assert 0.4 < view.scale < 0.5


def test_the_wheel(view, monkeypatch):
    def turn(keys):
        monkeypatch.setattr(canvas_view, "held_keys", lambda: keys)
        event = SimpleNamespace(scroll_delta=ft.Offset(0, 80), local_position=ft.Offset(10, 10))
        asyncio.run(view.on_wheel(event))
        return view.viewer.translation_x, view.viewer.translation_y

    assert turn((False, False)) == (0, -80)
    assert turn((False, True)) == (-80, -80)
    view.in_scroll = True
    assert turn((False, False)) == (-80, -80)  # the container scrolls instead
    assert turn((False, False)) == (-80, -160)
    turn((True, False))
    assert view.scale < 1


def test_the_theme_is_remembered(tmp_path):
    prefs = Preferences(tmp_path)
    view = CanvasView(prefs)
    assert view.mode == ft.ThemeMode.SYSTEM
    view.set_mode(ft.ThemeMode.DARK)
    assert CanvasView(prefs).mode == ft.ThemeMode.DARK
    assert prefs.get("theme") is None  # not the one of the Studio


def test_names_and_handles_keep_their_size(view):
    grip = view.keep_size(ft.Container(), ft.Alignment.CENTER)
    asyncio.run(view.zoom_to(2))
    assert grip.scale.scale == 0.5


def test_the_zoom_keys_run_in_the_page():
    """`page.run_task` takes only coroutine functions."""
    for action, _ in ZOOM_KEYS.values():
        assert inspect.iscoroutinefunction(action)


def test_a_hidden_view_comes_back_as_it_was(view):
    """Flutter forgets the zoom and the position of what is not on the screen."""
    asyncio.run(view.zoom_to(2, (300, 200)))
    left, top = view.viewer.translation_x, view.viewer.translation_y
    asyncio.run(view.keep())
    view.viewer = Viewer()
    asyncio.run(view.on_view_size(SimpleNamespace(width=1000, height=800)))
    assert view.viewer.scale == view.scale == 2
    assert (view.viewer.translation_x, view.viewer.translation_y) == (left, top)
