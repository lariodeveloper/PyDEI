"""Color and font dialogs (spec 2026-12-25-inspector-editors)."""

import asyncio
import re
import sys

import flet as ft
import pytest

from pydei.core import COLOR_ROLES
from pydei.studio import pickers
from pydei.studio.fonts import installed_fonts


class FakePage:
    def show_dialog(self, dialog):
        self.dialog = dialog

    def pop_dialog(self):
        self.dialog = None


def every(control, kind):
    found = [control] if isinstance(control, kind) else []
    children = [getattr(control, "content", None), *(getattr(control, "controls", None) or [])]
    return found + [c for child in children if child is not None for c in every(child, kind)]


def answer(pick, current, act):
    """The result of `pick` when the user does `act(dialog)`."""

    async def main():
        page = FakePage()
        task = asyncio.create_task(pick(page, current))
        await asyncio.sleep(0)
        act(page.dialog)
        return await task

    return asyncio.run(main())


def click(kind, index):
    return lambda dialog: every(dialog.content, kind)[index].on_click(None)


def test_choose_a_theme_color():
    assert answer(pickers.pick_color, None, click(ft.TextButton, 1)) == COLOR_ROLES[1]


def test_choose_a_fixed_color():
    assert answer(pickers.pick_color, None, click(ft.IconButton, 0)) == "#ffffff"


@pytest.mark.parametrize("index,result", [(0, ""), (1, None)])
def test_automatic_and_cancel(index, result):
    assert (
        answer(pickers.pick_color, "primary", lambda d: d.actions[index].on_click(None)) == result
    )


def test_click_outside_cancels():
    assert answer(pickers.pick_color, None, lambda d: d.on_dismiss(None)) is None


def test_fixed_colors_are_valid_and_unique():
    colors = [color for row in pickers.FIXED_COLORS for color in row]
    assert len(set(colors)) == len(colors) == 72
    assert all(re.fullmatch("#[0-9a-f]{6}", color) for color in colors)


def test_choose_a_font(monkeypatch):
    monkeypatch.setattr(pickers, "installed_fonts", lambda: {"Arial": False, "Wingdings": True})
    monkeypatch.setattr(ft.ListView, "update", lambda self: None)

    def act(dialog):
        texts = [t for t in every(dialog.content, ft.Text) if t.value in ("Arial", "Wingdings")]
        assert [t.font_family for t in texts] == ["Arial", None]
        search = every(dialog.content, ft.TextField)[0]
        search.value = "wing"
        search.on_change(object())
        click(ft.TextButton, 0)(dialog)

    assert answer(pickers.pick_font, "", act) == "Wingdings"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows fonts")
def test_installed_fonts():
    fonts = installed_fonts()
    assert fonts["Arial"] is False
    assert list(fonts) == sorted(fonts, key=str.lower)
    assert fonts["Wingdings"] is True
    assert "System" not in fonts  # a bitmap font
    assert "Arial Black" not in fonts  # a weight of Arial: Flutter knows no such family
