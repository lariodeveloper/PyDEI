"""Menus, tool bars, shortcuts and the menu of the right button (spec 2026-12-27-menus)."""

import asyncio
import json
import sys
import uuid
from types import SimpleNamespace

import flet as ft
import msgpack
import pytest
from flet.controls import context
from flet.controls.base_control import BaseControl
from flet.messaging.protocol import configure_encode_object_for_msgpack
from flet.messaging.session import Session

from pydei.runtime import Dialog, Form, dialog, menus, run, updates

ENCODE = configure_encode_object_for_msgpack(BaseControl)


def node(kind, name, *children, call=None, **props):
    return {
        "id": str(uuid.uuid4()),
        "type": kind,
        "name": name,
        "props": props,
        "events": {"on_click": call} if call else {},
        "children": list(children),
    }


class App:
    """A form on a real Flet page with no window. Its methods write their name in `log`."""

    def __init__(self, tmp_path, monkeypatch):
        self.log, self.folder = [], tmp_path
        monkeypatch.setitem(sys.modules, "app_main", SimpleNamespace(__file__=str(tmp_path / "x")))
        monkeypatch.setattr(ft, "run", lambda main: setattr(self, "main", main))
        monkeypatch.setattr(context._app_update_behavior, "_auto_update_enabled", True)

    def form(self, name, *children, base=Form):
        app = self
        root = node(base.__name__, name, *children)
        text = json.dumps({"schema_version": 1, "form": root})
        (self.folder / f"{name}.pydeiform").write_text(text, encoding="utf-8")

        def method(word):
            return lambda self, e: app.log.append(word)

        methods = {word: method(word) for word in ("new", "edit", "delete", "other")}
        module = {"__module__": "app_main", "__pydeiform__": f"{name}.pydeiform"}
        return type(name.title(), (base,), module | methods)

    def run(self, steps, *children):
        app, cls = self, self.form("main", *children)

        class Main(cls):
            __module__ = "app_main"

            def __init__(self):
                super().__init__()
                app.window = self

        run(Main)

        async def main():
            def send(message):  # Flet gives the controls their parents while it encodes them
                msgpack.packb(message, default=ENCODE)

            conn = SimpleNamespace(pubsubhub=None, send_message=send)
            session = Session(conn)
            self.page = session.page
            send(session.get_page_patch())
            context._context_page.set(self.page)
            await self.main(self.page)
            self.page.width, self.page.height = 800, 600
            await later()
            await steps(self.window)

        try:
            asyncio.run(main())
        finally:
            updates.set_loop(None)
            dialog.set_page(None)

    async def key(self, name, **held):
        held = {"ctrl": False, "alt": False, "shift": False} | held
        self.log.clear()
        await self.page.on_keyboard_event(SimpleNamespace(key=name, **held))
        await later()
        return self.log[:]

    async def right_click(self, component, y=0.0, at=(10, 20)):
        """It goes on while the menu is open."""
        x_y = SimpleNamespace(x=at[0], y=at[1])
        event = SimpleNamespace(local_position=SimpleNamespace(x=0, y=y), global_position=x_y)
        task = asyncio.create_task(component._box.content.on_secondary_tap_up(event))
        await later()
        return task


async def later():
    for _ in range(30):
        await asyncio.sleep(0)


@pytest.fixture
def app(tmp_path, monkeypatch):
    return App(tmp_path, monkeypatch)


def file_menu():
    return node(
        "MenuBar",
        "bar",
        node(
            "Menu",
            "file",
            node("MenuItem", "new_item", text="New", shortcut="Ctrl+N", icon="add", call="new"),
            node("Menu", "export", node("MenuItem", "pdf", text="PDF"), text="Export"),
            node("Separator", "line"),
            node("MenuItem", "exit_item", text="Exit", checked=True),
            text="File",
        ),
    )


def test_the_menus_of_the_window(app):
    async def steps(form):
        bar, menu = form.bar.control, form.file.control
        assert isinstance(bar, ft.MenuBar) and bar.controls[0] is menu
        assert menu.content.value == "File" and menu.leading is None
        item, export, line, last = menu.controls
        assert [part.value for part in item.content.controls] == ["New", "Ctrl+N"]
        assert item.leading.icon == ft.Icons.ADD
        assert isinstance(export, ft.SubmenuButton) and isinstance(line, ft.Divider)
        assert last.leading.icon == ft.Icons.CHECK
        assert item.content.width == last.content.width == export.content.width + 32
        form.exit_item.checked = False
        assert isinstance(last.leading, ft.Container)  # the texts stay in line
        form.exit_item.text = "A text that needs a menu wider than the others"
        assert item.content.width == last.content.width > 300
        await item.on_click(None)
        assert app.log == ["new"]
        await last.on_click(None)  # Material shows an item without one as disabled

    app.run(steps, file_menu())


def test_a_disabled_menu_does_not_open(app):
    async def steps(form):
        menu = form.file.control
        items = menu.controls
        form.file.disabled = True
        assert menu.controls == []  # as Material does it
        form.exit_item.text = "A text that needs a menu wider than the others"
        form.file.disabled = False
        assert menu.controls == items and items[0].content.width > 300
        form.bar.disabled = True
        assert menu.controls == []
        form.bar.disabled = False
        assert menu.controls == items

    app.run(steps, file_menu())


def test_an_unknown_icon():
    assert menus.icon("no_such_icon").icon == ft.Icons.QUESTION_MARK


def test_bars_touch_the_borders(app):
    async def steps(form):
        root = form.controls[0]
        *bars, body = root.controls
        assert bars == [form.bar._box, form.tools._box] and body.padding == 10
        assert body.content.controls == [form.label1._box] and app.page.padding == 0
        assert form.tools._box.bgcolor == ft.Colors.SURFACE_CONTAINER
        form.tools.bgcolor = "primary"
        assert form.tools._box.bgcolor == ft.Colors.PRIMARY
        assert form.bar._box.bgcolor == ft.Colors.SURFACE_CONTAINER
        form.bar.bgcolor = "#112233"
        assert form.bar._box.bgcolor == "#112233"
        form.bar.bgcolor = "primary"
        assert form.bar._box.bgcolor == ft.Colors.PRIMARY

    tools = node("ToolBar", "tools", node("Separator", "rule"))
    app.run(steps, file_menu(), node("ContextMenu", "menu"), tools, node("Label", "label1"))


def test_a_form_without_bars(app):
    async def steps(form):
        assert app.page.padding == 10
        assert form.controls[0].controls == [form.label1._box, form.tools._box]

    app.run(steps, node("Label", "label1"), node("ToolBar", "tools"))


def test_buttons_with_an_icon(app):
    async def steps(form):
        only = form.only.control
        assert (only.content.icon, only.icon) == (ft.Icons.ADD, None)
        assert only.content.semantics_label == "New bill"
        assert only.bgcolor == ft.Colors.TRANSPARENT and only.elevation == 0
        assert only.style.padding == ft.Padding.all(8)
        both = form.both.control
        assert both.content == "New" and both.icon.icon == ft.Icons.ADD and both.style is None
        form.both.text = ""
        assert both.icon is None and both.style.padding == ft.Padding.all(8)
        form.only.bgcolor = "primary"
        form.only.bgcolor = None
        assert only.bgcolor == ft.Colors.TRANSPARENT

    only = node("Button", "only", text="", icon="add", tooltip="New bill")
    both = node("Button", "both", text="New", icon="add")
    app.run(steps, node("ToolBar", "tools", only), both)


def test_shortcuts(app):
    async def steps(form):
        assert await app.key("n", ctrl=True) == ["new"]
        assert await app.key("N") == await app.key("N", ctrl=True, shift=True) == []
        assert await app.key("F2") == ["edit"]
        form.button1.disabled = True  # the next one with the shortcut
        assert await app.key("F2") == ["other"]
        form.file.disabled = True
        assert await app.key("N", ctrl=True) == []

    app.run(
        steps,
        file_menu(),
        node("Button", "button1", shortcut="F2", call="edit"),
        node("Button", "button2", shortcut="F2", call="other"),
    )


def test_delete_is_for_a_table(app, monkeypatch):
    async def steps(form):
        assert await app.key("Delete") == []
        form.table1.control.keys.on_focus(None)
        assert await app.key("Delete") == ["delete"]
        form.table1.control.keys.on_blur(None)

    app.run(steps, node("Table", "table1"), node("Button", "b", shortcut="Delete", call="delete"))


def test_a_dialog_has_its_own_shortcuts(app):
    async def steps(form):
        box = app.form("ask", node("Button", "ok", shortcut="F3", call="edit"), base=Dialog)()
        showing = asyncio.create_task(box.show_async())
        await later()
        assert await app.key("F2") == []
        assert await app.key("F3") == ["edit"]
        showing.cancel()

    app.run(steps, node("Button", "button1", shortcut="F2", call="new"))


def test_escape_that_closes_a_menu_does_nothing_else(app):
    async def steps(form):
        form.file.control.on_open(None)
        assert await app.key("Escape") == []
        form.file.control.on_close(None)
        assert await app.key("Escape") == ["other"]

    app.run(steps, file_menu(), node("Button", "b", cancel=True, call="other"))


def row_menu():
    return node(
        "ContextMenu",
        "row_menu",
        node("MenuItem", "edit_item", text="Edit", shortcut="F2", call="edit"),
        node("Menu", "more", node("MenuItem", "delete_item", text="Delete", call="delete")),
        node("MenuItem", "nothing", text="Nothing"),
    )


def test_the_right_button(app, monkeypatch):
    async def steps(form):
        box = form.row_menu.control
        opened = await app.right_click(form.label1)
        assert box.open and (box.inset_padding.left, box.inset_padding.top) == (10, 20)
        assert box not in form.controls[0].controls
        assert await app.key("Escape") == []  # it only closes the menu
        clicking = asyncio.create_task(form.delete_item.control.on_click(None))
        await later()
        assert not box.open and app.log == []  # it waits until the menu is gone
        await box._trigger_event("dismiss", None)
        await asyncio.gather(opened, clicking)
        assert app.log == ["delete"] and not menus.opened

    monkeypatch.setattr(menus.MenuBox, "update", lambda self: None)
    app.run(steps, row_menu(), node("Label", "label1", context_menu="row_menu"))


def test_a_context_menu_stays_in_the_window(app):
    async def steps(form):
        box = form.row_menu.control
        task = await app.right_click(form.label1, at=(790, 590))
        assert box.inset_padding.left == 790 - box.content.width
        assert box.inset_padding.top == 600 - 3 * 36 - 12
        await box._trigger_event("dismiss", None)
        await task

    app.run(steps, row_menu(), node("Label", "label1", context_menu="row_menu"))


def test_when_no_menu_opens(app):
    async def steps(form):
        box = form.row_menu.control
        for name in ("edit_item", "more", "nothing"):
            getattr(form, name).visible = False
        await (await app.right_click(form.label1))
        form.edit_item.visible = True
        form.label1.context_menu = "other"
        await (await app.right_click(form.label1))
        form.label1.context_menu = "row_menu"
        form.column1.disabled = True
        await (await app.right_click(form.label1))
        assert not box.open
        assert form.label2._box.data is None
        form.label2.context_menu = "row_menu"
        assert isinstance(form.label2._box.content, ft.GestureDetector)

    label = node("Label", "label1", context_menu="row_menu")
    app.run(steps, row_menu(), node("Column", "column1", label), node("Label", "label2"))


def test_the_right_button_in_a_table(app):
    async def steps(form):
        table, view = form.table1, form.table1.control
        focused = []

        async def focus():
            focused.append(form.row_menu.control.open)

        view.keys.focus = focus
        table.rows = [["a"], ["b"], ["c"]]
        view.set_viewport(200)
        task = await app.right_click(table, y=41 + 36 + 5)
        assert table.selected_index == 1 and focused == [False]
        await form.row_menu.control._trigger_event("dismiss", None)
        await task
        assert len(focused) == 2  # it goes back to the table
        for y in (5, 41 + 3 * 36 + 5, 300):  # the header, under the rows, the footer
            task = await app.right_click(table, y=y)
            await form.row_menu.control._trigger_event("dismiss", None)
            await task
            assert table.selected_index == 1

    table = node("Table", "table1", columns=[{"title": "A"}], context_menu="row_menu")
    app.run(steps, row_menu(), table)
