"""An app made with PyDEI must not cost more than the same one written in Flet: an event sends
what the code changed, and never compares the whole page (RNF-019)."""

import asyncio
import json
import subprocess
import sys
import threading
import uuid
from datetime import date
from types import SimpleNamespace

import flet as ft
import msgpack
import pytest
from flet.controls import context
from flet.controls.base_control import BaseControl
from flet.messaging.protocol import configure_encode_object_for_msgpack
from flet.messaging.session import Session

from pydei.core import (
    Color,
    Columns,
    Date,
    IconName,
    Mask,
    MenuName,
    Number,
    Options,
    Shortcut,
    Spacing,
)
from pydei.runtime import Form, run, updates
from pydei.runtime.components import COMPONENT_CLASSES

ENCODE = configure_encode_object_for_msgpack(BaseControl)


class App:
    """A form on a real Flet page, with no window. `sent`: the controls that were compared."""

    def __init__(self, monkeypatch, tmp_path, methods, nodes, events=None):
        self.sent, self.messages = [], []
        node = {"id": str(uuid.uuid4()), "type": "Form", "name": "main"}
        form = {**node, "props": {}, "events": events or {}, "children": nodes}
        path = tmp_path / "main.pydeiform"
        path.write_text(json.dumps({"schema_version": 1, "form": form}), encoding="utf-8")
        module = SimpleNamespace(__file__=str(tmp_path / "main.py"))
        monkeypatch.setitem(sys.modules, "app_main", module)
        monkeypatch.setattr(context._app_update_behavior, "_auto_update_enabled", True)
        made = self

        class Main(Form):
            __module__ = "app_main"
            __pydeiform__ = "main.pydeiform"

            def __init__(self):
                super().__init__()
                made.form = self

        for name, method in methods.items():
            setattr(Main, name, method)
        monkeypatch.setattr(ft, "run", lambda main: setattr(self, "main", main))
        run(Main)

    def run(self, steps):
        async def main():
            conn = SimpleNamespace(pubsubhub=None, send_message=self.send)
            self.session = Session(conn)
            self.page = self.session.page
            self.send(self.session.get_page_patch())  # what Flet sends first
            patch = self.session.patch_control
            self.session.patch_control = lambda c, *a, **k: (self.sent.append(c), patch(c, *a, **k))
            context._context_page.set(self.page)
            await self.main(self.page)
            await asyncio.sleep(0)
            self.sent.clear()
            self.messages.clear()
            await steps(self)
            await asyncio.sleep(0.01)

        try:
            asyncio.run(main())
        finally:
            updates.set_loop(None)

    def send(self, message):
        """Flet keeps the values it encodes, to compare them the next time."""
        self.messages.append(msgpack.packb(message, default=ENCODE))

    async def event(self, control, name, data=None):
        await asyncio.create_task(control._trigger_event(name, data))
        await asyncio.sleep(0)


def node(type_name, name, children=(), events=None, **props):
    return {
        "id": str(uuid.uuid4()),
        "type": type_name,
        "name": name,
        "props": props,
        "events": events or {},
        "children": list(children),
    }


BUTTON = node("Button", "button1", events={"on_click": "clicked"})


@pytest.fixture
def app(monkeypatch, tmp_path):
    return lambda methods, nodes, **more: App(monkeypatch, tmp_path, methods, nodes, **more)


def click(app):
    return app.event(app.form.button1.control, "click")


def test_an_event_that_changes_nothing_sends_nothing(app):
    made = app({"clicked": lambda self, e: None}, [BUTTON])
    made.run(click)
    assert made.sent == []


@pytest.mark.parametrize(("name", "value", "boxed"), [("value", "new", False), ("width", 9, True)])
def test_an_assignment_compares_only_what_it_changed(app, name, value, boxed):
    made = app(
        {"clicked": lambda self, e: setattr(self.label1, name, value)},
        [BUTTON, node("Label", "label1")],
    )
    made.run(click)
    label = made.form.label1
    assert made.sent == [label._box if boxed else label._control]


def test_assignments_in_a_worker_thread_send_each_component_once(app):
    def clicked(self, e):
        done = threading.Event()
        updates.app_loop().call_soon_threadsafe(done.wait)  # the loop is busy meanwhile
        for text in "abc":
            self.label1.value = text
        self.label1.bold = True
        self.label1.width = 90
        done.set()

    made = app({"clicked": clicked}, [BUTTON, node("Label", "label1")])
    made.run(click)
    assert made.sent == [made.form.label1._control, made.form.label1._box]


@pytest.mark.parametrize("kind", ["def", "async def"])
def test_a_change_in_the_flet_control_shows_without_comparing_the_page(app, kind):
    def clicked(self, e):
        self.label1.control.selectable = True

    async def clicked_async(self, e):
        clicked(self, e)

    method = clicked if kind == "def" else clicked_async
    made = app({"clicked": method}, [BUTTON, node("Label", "label1")])
    made.run(click)
    assert made.sent == [made.form.label1._box]


def test_a_change_in_the_page_shows(app):
    def clicked(self, e):
        self.page.title = "New"

    made = app({"clicked": clicked}, [BUTTON])
    made.run(click)
    assert made.sent == [made.page]


def test_a_method_that_fails_still_shows_what_it_changed(app):
    def clicked(self, e):
        self.label1.control.selectable = True
        raise ValueError("bad")

    made = app({"clicked": clicked}, [BUTTON, node("Label", "label1")])
    made.run(click)
    assert made.form.label1._box in made.sent


def test_a_key_sends_nothing(app):
    made = app({}, [node("TextField", "field1")])
    keys = {"key": "A", "shift": False, "ctrl": False, "alt": False, "meta": False}
    made.run(lambda app: app.event(app.page, "keyboard_event", keys))
    assert made.sent == []


@pytest.mark.parametrize(
    "type_name", [t for t in COMPONENT_CLASSES if t not in ("Tab", "ContextMenu")]
)
def test_every_property_assigned_reaches_the_screen(app, type_name):
    """After any assignment, comparing the whole page finds nothing left to send."""
    values = {bool: True, int: 7, float: 7.5, str: "x", Color: "#112233"}
    values |= {Spacing: 3, Options: ["a", "x"]}
    values |= {Columns: [{"title": "B"}], Date: date(2026, 12, 31), Number: 5, Mask: "00-00"}
    values |= {IconName: "add", MenuName: "menu", Shortcut: "F2"}
    props = {"columns": [{"title": "A"}]} if type_name == "Table" else {}
    shown = node(type_name, "it", **props)
    if type_name in ("MenuItem", "Separator"):
        shown = node("Menu", "menu1", [shown])
    if type_name in ("Menu", "MenuItem", "Separator"):
        shown = node("MenuBar", "bar", [shown])

    async def assign(app):
        component = app.form.it
        for name, prop in component._props.items():
            if (type_name, name) in (("Select", "search"), ("FormView", "form")):
                continue  # only the designer sets it, or it is not a value
            choices = [c for c in prop.choices or () if c != prop.default]
            value = choices[0] if choices else not prop.default if prop.type is bool else None
            setattr(component, name, values[prop.type] if value is None else value)
            await asyncio.sleep(0)
            app.messages.clear()
            app.page.update()
            left = app.messages.pop() if app.messages else None
            app.messages.clear()
            app.page.update()  # Flet sends the style of a button each time
            assert left in (None, *app.messages), name

    app({}, [shown]).run(assign)


def test_opening_the_menu_of_a_select_sends_nothing(app):
    made = app({}, [node("Select", "select1", options=["a"])])
    made.run(lambda app: app.event(app.form.select1.control, "click"))
    assert made.sent == []


def test_scrolling_a_table_sends_nothing(app):
    async def scroll(app):
        app.form.table1.rows = [[i] for i in range(50)]
        await asyncio.sleep(0)
        app.sent.clear()
        data = {
            "event_type": "update",
            "pixels": 5.0,
            "min_scroll_extent": 0.0,
            "max_scroll_extent": 99.0,
            "viewport_dimension": 9.0,
        }
        await app.event(app.form.table1.control.list, "scroll", data)
        assert app.form.table1.control._offset == 5.0

    made = app({}, [node("Table", "table1", columns=[{"title": "A"}])])
    made.run(scroll)
    assert made.sent == []


def test_the_rows_of_a_table_are_compared_only_when_they_change(app):
    """A long table is thousands of controls: the focus and the page leave them alone."""

    async def steps(app):
        table = app.form.table1
        table.rows = [["Ana"], ["Bia"]]
        await asyncio.sleep(0)
        assert b"Bia" in b"".join(app.messages)
        line = table.control.list.controls[0]
        line.content.tooltip = "unseen"
        app.messages.clear()
        await app.event(table.control.keys, "focus")
        app.page.update()
        assert app.messages and b"unseen" not in b"".join(app.messages)

    app({}, [node("Table", "table1", columns=[{"title": "A"}])]).run(steps)


def test_on_load_shows_what_it_changed(app):
    async def loaded(self, e):
        self.label1.control.selectable = True

    made = app({"loaded": loaded}, [node("Label", "label1")], events={"on_load": "loaded"})

    async def nothing(app):
        assert app.form.label1.control.selectable

    made.run(nothing)


def test_the_runtime_loads_no_heavy_library():
    code = "import pydei.runtime, sys; print(*{'pydantic', 'pydei.designer'} & set(sys.modules))"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.split() == []
