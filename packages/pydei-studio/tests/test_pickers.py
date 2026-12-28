"""Color and font dialogs (spec 2026-12-25-inspector-editors)."""

import asyncio
import re
import sys
from datetime import UTC, date, datetime
from functools import partial
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import COLOR_ROLES, IconName, Mask, PropSpec, check_value
from pydei.studio import pickers
from pydei.studio.fonts import installed_fonts
from pydei.studio.strings import MASKS


class FakePage:
    on_keyboard_event = None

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


def write_options(text):
    def act(dialog):
        [field] = every(dialog.content, ft.TextField)
        field.value = text
        field.update = lambda: None
        dialog.actions[0].on_click(None)
        if field.error:
            errors.append(field.error)
            dialog.actions[-1].on_click(None)

    errors = []
    return act, errors


def test_write_the_options():
    act, errors = write_options("SP\n\n RJ \n")
    assert answer(pickers.pick_options, ("MG",), act) == ["SP", "RJ"] and errors == []
    act, errors = write_options("SP\nSP")
    assert answer(pickers.pick_options, None, act) is None
    assert errors == ["'SP' is repeated"]
    act, _ = write_options("SP, RJ")
    assert answer(pickers.pick_options, None, act) == ["SP", "RJ"]
    series = partial(pickers.pick_options, series=True)
    assert answer(series, None, write_options("Paid, net")[0]) == ["Paid, net"]
    act, _ = write_options("")
    assert answer(pickers.pick_options, ("MG",), act) == []


def test_choose_an_image(tmp_path, monkeypatch):
    def pick(page, current):
        return pickers.pick_image(page, current, tmp_path / "app")

    photo = tmp_path / "photo.png"
    photo.touch()
    chosen = [SimpleNamespace(path=str(photo))]

    class FakePicker:
        async def pick_files(self, **kwargs):
            return chosen

    monkeypatch.setattr(ft, "FilePicker", FakePicker)

    def add(dialog):
        [button] = every(dialog.content, ft.OutlinedButton)
        asyncio.get_running_loop().create_task(button.on_click(None))

    assert answer(pick, "", add) == "photo.png"
    assert (tmp_path / "app/src/assets/photo.png").is_file()
    assert answer(pick, "photo.png", click(ft.TextButton, 0)) == "photo.png"
    assert answer(pick, "photo.png", lambda d: d.actions[0].on_click(None)) == ""


def test_write_the_columns():
    def act(dialog):
        def lines():
            return [every(row, ft.TextField) for row in every(dialog.content, ft.Row)[:-1]]

        def press(line, button):
            every(every(dialog.content, ft.Row)[line], ft.IconButton)[button].on_click(None)

        def accept():
            dialog.actions[0].on_click(None)

        [error] = [t for t in every(dialog.content, ft.Text) if t.color == ft.Colors.ERROR]
        ((title, width, _),) = lines()
        assert (title.value, width.value) == ("Name", "80")
        width.value = "wide"
        accept()
        assert error.value == "wide: it must be a whole number"
        width.value = "0"
        accept()
        assert "1 or more" in error.value
        width.value = " "
        title.on_submit(None)  # Enter: another one
        lines()[1][0].value = "Age"
        [_, _, align, _] = every(dialog.content, ft.Dropdown)
        align.value = "end"
        press(1, 0)  # up
        press(1, 0)
        press(0, 1)  # down and up again
        press(1, 0)
        title.on_submit(None)
        press(2, 2)  # deleted
        title.on_submit(None)  # an empty one does not count
        accept()

    found = answer(pickers.pick_columns, ({"title": "Name", "width": 80},), act)
    assert found == [{"title": "Name"}, {"title": "Age", "align": "end"}]


def test_the_first_column():
    def act(dialog):
        title, width, _ = every(dialog.content, ft.TextField)
        title.value, width.value = "Name", "90"
        dialog.actions[0].on_click(None)

    assert answer(pickers.pick_columns, None, act) == [{"title": "Name", "width": 90}]


def test_the_format_of_a_column():
    def act(dialog):
        [error] = [t for t in every(dialog.content, ft.Text) if t.color == ft.Colors.ERROR]
        *_, decimals = every(dialog.content, ft.TextField)
        align, kind = every(dialog.content, ft.Dropdown)
        assert decimals.disabled

        def choose(value):
            kind.value = value
            kind.on_select(None)

        choose("number")
        assert align.value == "end" and not decimals.disabled
        choose("date")
        assert align.value == "start" and decimals.disabled
        choose("number")
        decimals.value = "two"
        dialog.actions[0].on_click(None)
        assert error.value == "two: it must be a whole number"
        decimals.value = "0"
        dialog.actions[0].on_click(None)

    amount = {"title": "Amount", "align": "end", "format": "number", "decimals": 0}
    assert answer(pickers.pick_columns, ({"title": "Amount"},), act) == [amount]
    accept = lambda dialog: dialog.actions[0].on_click(None)  # noqa: E731
    assert answer(pickers.pick_columns, (amount,), accept) == [amount]


def test_choose_a_date():
    def choose(picker):
        assert picker.value == date(2026, 12, 31)
        picker.value = datetime(2026, 5, 6).astimezone(UTC)
        picker.on_change(None)

    assert answer(pickers.pick_date, "2026-12-31", choose) == "2026-05-06"
    assert answer(pickers.pick_date, None, lambda picker: picker.on_dismiss(None)) is None


def test_choose_a_mask():
    def choose(dialog):
        lines = dialog.content.controls
        assert len(lines) == len(MASKS) and all(
            check_value(PropSpec("mask", Mask, ""), mask) is None for _, mask in MASKS
        )
        lines[0].on_click(None)

    assert answer(pickers.pick_mask, "", choose) == MASKS[0][1]


def test_choose_an_icon(monkeypatch):
    monkeypatch.setattr(ft.Column, "update", lambda self: None)

    def act(dialog):
        search, nothing, grid = dialog.content.controls
        assert [b.tooltip for b in grid.controls] == list(pickers.COMMON_ICONS)
        assert grid.controls[1].icon_color == ft.Colors.PRIMARY
        search.value = "no such icon"
        search.on_change(True)
        assert nothing.visible and not grid.controls
        search.value = "Shopping Cart"
        search.on_change(True)
        assert not nothing.visible
        grid.controls[0].on_click(None)

    assert answer(pickers.pick_icon, "edit", act) == "shopping_cart"


def test_the_common_icons_exist():
    names = pickers._icon_names()
    assert set(pickers.COMMON_ICONS) <= set(names)
    assert len(set(pickers.COMMON_ICONS)) == len(pickers.COMMON_ICONS)
    assert all(check_value(PropSpec("icon", IconName, ""), name) is None for name in names)


def test_type_a_shortcut(monkeypatch):
    monkeypatch.setattr(ft.Column, "update", lambda self: None)
    page = FakePage()

    def key(name, **held):
        held = {"ctrl": False, "alt": False, "shift": False} | held
        page.on_keyboard_event(SimpleNamespace(key=name, **held))

    async def main():
        page.on_keyboard_event = "the keys of the Studio"
        task = asyncio.create_task(pickers.pick_shortcut(page, ""))
        await asyncio.sleep(0)
        shown, error = page.dialog.content.controls
        ok = page.dialog.actions[0]
        key("Control Left", ctrl=True)
        key("Tab")
        assert shown.value.startswith("Press the keys")
        key("C", ctrl=True)
        assert (shown.value, error.value) == ("Ctrl+C", "Windows already uses Ctrl+C")
        ok.on_click(None)
        assert page.dialog is not None  # it is not accepted
        key("N", ctrl=True, shift=True)
        assert (shown.value, error.value) == ("Ctrl+Shift+N", "")
        ok.on_click(None)
        return await task

    assert asyncio.run(main()) == "Ctrl+Shift+N"
    assert page.on_keyboard_event == "the keys of the Studio"
