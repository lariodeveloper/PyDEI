"""The values and the search of a Select (spec 2026-12-27-select-value)."""

import asyncio
import uuid
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import Node
from pydei.runtime import dates, dialog, select_field, table, updates
from pydei.runtime.components import COMPONENT_CLASSES
from pydei.runtime.renderer import build_control
from pydei.runtime.search_window import SearchWindow, found

SUPPLIERS = {
    42: "Padaria S\u00e3o Jo\u00e3o",
    7: "Jo\u00e3o Materiais",
    9: "Mercado",
    10: "Mercado",
}


def make(kind="Select", **props):
    node = Node(id=str(uuid.uuid4()), type=kind, name="who", props=props)
    return COMPONENT_CLASSES[kind](node, *build_control(node, []))


@pytest.mark.parametrize(
    ("kind", "props"), [("Select", {}), ("Select", {"search": True}), ("RadioGroup", {})]
)
def test_a_value_for_each_text(kind, props):
    who = make(kind, **props)
    who.options = SUPPLIERS
    assert who.value is None and who.text == ""
    who.value = 10  # another one has the same name
    assert who.value == 10 and type(who.value) is int and who.text == "Mercado"
    who.options = {10: "Mercado Novo", 1: "Other"}
    assert (who.value, who.text) == (10, "Mercado Novo")
    who.options = {1: "Other"}
    assert (who.value, who.text) == (None, "")
    with pytest.raises(ValueError, match="who.value: 42 is not one of the options"):
        who.value = 42
    who.value = 1
    who.value = None
    assert who.value is None
    who.options = ["SP", "RJ"]
    who.value = "RJ"
    assert (who.value, who.text, who.options) == ("RJ", "RJ", ("SP", "RJ"))
    assert "text" in dir(who)


def test_options_that_are_wrong():
    who = make(options=["SP"], value="SP")
    with pytest.raises(TypeError, match=r"who.options: the text of 1 is a NoneType, not a str"):
        who.options = {1: None}
    with pytest.raises(ValueError, match="who.options: None cannot be a value: it is no choice"):
        who.options = {None: "None"}
    who.options = {1: "One"}
    with pytest.raises(TypeError):
        who.options[2] = "Two"  # the screen would not change
    with pytest.raises(ValueError, match="is not one of the options"):
        who.value = [1]
    with pytest.raises(AttributeError, match="who.search: set it in the designer"):
        who.search = True


def test_the_menu_shows_the_texts():
    who = make()
    who.options = SUPPLIERS
    keys = [option.key for option in who.control.options]
    assert len(set(keys)) == 4 and [o.text for o in who.control.options] == [*SUPPLIERS.values()]
    who.control.value = keys[2]  # the user chose it
    assert who.value == 9


def test_a_radio_for_each_option():
    who = make("RadioGroup")
    who.options = SUPPLIERS
    radios = who.control.radios
    assert who.control.content.controls[1].controls == radios
    assert [r.label for r in radios] == [*SUPPLIERS.values()]
    who.control.value = radios[2].value  # the user chose it
    assert (who.value, who.text) == (9, "Mercado")


def test_what_is_found():
    assert found(SUPPLIERS, "joao") == [7, 42]  # first the ones that start with it
    assert found(SUPPLIERS, " MERCADO ") == [9, 10]
    assert found(SUPPLIERS, "") == [*SUPPLIERS]
    assert found(SUPPLIERS, "x") == []


class FakePage:
    height = 600

    def __init__(self):
        self.shown = []

    def show_dialog(self, alert):
        self.shown.append(alert)
        alert.open = True
        alert.update = lambda: alert.on_dismiss(None)
        alert.content.on_size_change(None)

    def update(self, *controls):
        pass


@pytest.fixture
def screen(monkeypatch):
    page = FakePage()
    monkeypatch.setattr(dialog, "_open", [])
    monkeypatch.setattr(updates, "_loop", None)
    monkeypatch.setattr(table, "focused", None)
    monkeypatch.setattr(dates, "region", lambda: dates.read_region("", "pt-BR"))
    monkeypatch.setattr(select_field.SearchField, "page", page)

    async def nothing(self, *args, **kwargs):
        pass

    monkeypatch.setattr(select_field.SearchField, "focus", nothing)
    monkeypatch.setattr(ft.ListView, "scroll_to", nothing)
    return page


async def later():
    for _ in range(5):
        await asyncio.sleep(0)


async def key(name):
    form = SimpleNamespace(_press=None)
    await dialog.on_key(SimpleNamespace(key=name, ctrl=False, alt=False, shift=False), form)
    await later()


def opened(screen):
    return table.focused


def test_choosing_with_the_keyboard(screen):
    who = make(search=True, label="Supplier")
    who.options = SUPPLIERS
    calls = []

    async def changed(e):
        calls.append(who.value)

    who.control.on_change = changed

    async def main():
        assert who.control.on_focus(None)
        opening = asyncio.create_task(key("Arrow Down"))
        await later()
        window = opened(screen)
        assert isinstance(window, SearchWindow) and not who.control.on_blur(None)
        assert [line.data for line in window.list.controls] == [*SUPPLIERS]
        window.field.value = "joao"
        window.field.on_change(None)
        assert [line.data for line in window.list.controls] == [7, 42]
        await key("Arrow Down")
        await key("Arrow Down")  # there is no other
        await key("Enter")  # the field does it
        assert not opening.done() and calls == []
        window.field.on_submit(None)
        await opening
        assert calls == [42] and who.text == SUPPLIERS[42]
        assert table.focused is None
        assert not who.control.on_focus(None)  # it had never left
        assert table.focused is who.control
        # The same one again is not a change. It is the highlighted one.
        opening = asyncio.create_task(key(" "))
        await later()
        assert opened(screen).at == 0
        opened(screen).field.on_submit(None)
        await opening
        assert calls == [42]
        assert not who.control.on_focus(None)
        opening = asyncio.create_task(key("Enter"))
        await later()
        await key("Escape")
        await opening
        assert calls == [42] and who.value == 42

    asyncio.run(main())


def test_choosing_with_the_mouse(screen):
    who = make(search=True)
    who.options = SUPPLIERS

    async def main():
        opening = asyncio.create_task(who.control.on_click(None))
        await later()
        window = opened(screen)
        window.list.controls[3].on_click(None)
        await opening
        assert who.value == 10
        opening = asyncio.create_task(who.control.on_click(None))
        await later()
        clear, cancel = window_buttons(screen)
        assert (clear.content, cancel.content) == ("Limpar", "Cancelar")
        clear.on_click(None)
        await opening
        assert who.value is None
        who.disabled = True
        await who.control.on_click(None)
        assert len(screen.shown) == 2

    asyncio.run(main())


def window_buttons(screen):
    return screen.shown[-1].content.content.controls[-1].controls


def test_many_options(screen):
    who = make(search=True)
    who.options = {i: f"Supplier {i:04}" for i in range(1000)}
    who.value = 512

    async def main():
        opening = asyncio.create_task(who.control.on_click(None))
        await later()
        window = opened(screen)
        assert len(window.list.controls) == 100 and "100" in window.note.value
        assert window.list.height == 240  # 6 lines: the buttons must be in sight too
        await key("Page Down")
        assert window.at == 6
        window.field.value = "0512"
        window.field.on_change(None)
        assert len(window.list.controls) == 1 and window.note.value == ""
        window.field.value = "zz"
        window.field.on_change(None)
        assert window.note.value == "Nenhum resultado"
        window.field.on_submit(None)  # there is nothing to choose
        await later()
        assert not opening.done()
        window_buttons(screen)[1].on_click(None)
        await opening
        assert who.value == 512

    asyncio.run(main())


def test_a_search_field_that_leaves_the_screen_loses_the_focus(screen):
    who = make(search=True)
    who.control.on_focus(None)
    who.control.will_unmount()
    assert table.focused is None
