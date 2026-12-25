"""The Debug tab (RF-018): the call stack and the variables of a paused app."""

import asyncio
from pathlib import Path

import flet as ft

from pydei.studio.debug_panel import DebugPanel


def _v(name, value, type_="str", ref=0):
    return {"name": name, "value": value, "type": type_, "variablesReference": ref}


def _frame(id_, name, path, line):
    return {"id": id_, "name": name, "line": line, "source": {"path": str(path)}}


class App:
    """A paused app: its frames, scopes and variables by reference."""

    def __init__(self, root: Path) -> None:
        self.main = root / "main_window.py"
        self.frames = [
            _frame(1, "show_notes", self.main, 12),
            _frame(2, "on_add_button_click", self.main, 20),
        ]
        self.scopes = {1: [("Locals", 10), ("Globals", 11)], 2: [("Locals", 20), ("Globals", 11)]}
        self.vars = {
            10: [_v("note", "'milk'"), _v("self", "<MainWindow>", "MainWindow", 30)],
            11: [_v("asyncio", "<module>", "module", 31), _v("LIMIT", "3", "int")],
            20: [_v("event", "Event()", "Event", 32)],
            30: [
                _v("title", "'a'"),
                _v("me", "<MainWindow>", "MainWindow", 30),
                _v("len()", "2", "int"),
                _v("_build", "<bound method>", "method", 33),
            ],
        }
        self.asked: list = []
        self.gate: asyncio.Event | None = None
        self.opened: list = []
        self.texts: list = []
        self.panel = DebugPanel(self.ask, self.on_frame, lambda *a: self.texts.append(a))

    async def ask(self, command, **args):
        self.asked.append((command, args))
        if self.gate is not None:
            await self.gate.wait()
        if command == "stackTrace":
            return {"stackFrames": self.frames}
        if command == "scopes":
            pairs = self.scopes[args["frameId"]]
            return {"scopes": [{"name": n, "variablesReference": r} for n, r in pairs]}
        if command == "variables":
            found = self.vars.get(args["variablesReference"])
            return None if found is None else {"variables": found}
        if args["expression"] == "nope":
            return None
        return {"result": "'milk'", "type": "method" if "go" in args["expression"] else "str"}

    async def on_frame(self, path, line):
        self.opened.append((path, line))


def _texts(control) -> str:
    """What a row shows, with the arrows as + and -."""
    if isinstance(control, ft.Text):
        return control.value
    if isinstance(control, ft.Icon):
        return {ft.Icons.EXPAND_MORE: "-", ft.Icons.CHEVRON_RIGHT: "+"}.get(control.icon, "")
    inner = getattr(control, "content", None) or getattr(control, "controls", None) or []
    parts = [_texts(c) for c in (inner if isinstance(inner, list) else [inner])]
    return " ".join(p for p in parts if p)


def _rows(view) -> list[str]:
    return [_texts(c) for c in view.controls]


async def _click(panel, name):
    row = next(c for c in panel.variables.controls if name in _texts(c).split())
    await row.on_click(None)


def test_stack_and_locals(tmp_path):
    app = App(tmp_path)

    async def flow():
        await app.panel.show(1)
        assert _rows(app.panel.stack) == [
            "show_notes main_window.py:12",
            "on_add_button_click main_window.py:20",
        ]
        assert _rows(app.panel.variables) == [
            "- Locals",
            "note 'milk' str",
            "+ self <MainWindow> MainWindow",
            "+ Globals",
        ]
        assert app.opened == []  # stopping already opened the file

    asyncio.run(flow())


def test_children_load_when_opened(tmp_path):
    app = App(tmp_path)

    async def flow():
        await app.panel.show(1)
        assert ("variables", {"variablesReference": 30}) not in app.asked
        await _click(app.panel, "self")
        # no methods, no len(); and "me", the object itself, stays closed
        assert _rows(app.panel.variables)[2:5] == [
            "- self <MainWindow> MainWindow",
            "title 'a' str",
            "+ me <MainWindow> MainWindow",
        ]
        await _click(app.panel, "Globals")
        assert _rows(app.panel.variables)[-2:] == ["- Globals", "LIMIT 3 int"]
        await _click(app.panel, "self")
        assert _rows(app.panel.variables)[2:4] == ["+ self <MainWindow> MainWindow", "- Globals"]

    asyncio.run(flow())


def test_open_items_stay_open_on_the_next_stop(tmp_path):
    app = App(tmp_path)

    async def flow():
        await app.panel.show(1)
        await _click(app.panel, "self")
        app.scopes[1] = [("Locals", 40), ("Globals", 11)]
        app.vars[40] = [_v("self", "<MainWindow>", "MainWindow", 41)]
        app.vars[41] = [_v("title", "'b'")]
        await app.panel.show(1)
        assert _rows(app.panel.variables) == [
            "- Locals",
            "- self <MainWindow> MainWindow",
            "title 'b' str",
            "+ Globals",
        ]

    asyncio.run(flow())


def test_another_frame(tmp_path):
    app = App(tmp_path)

    async def flow():
        await app.panel.show(1)
        await app.panel.stack.controls[1].on_click(None)
        assert app.opened == [(app.main, 20)]
        assert _rows(app.panel.variables)[1] == "+ event Event() Event"
        await app.panel.evaluate("event")
        assert app.asked[-1][1]["frameId"] == 2

    asyncio.run(flow())


def test_long_values_are_cut_and_shown_whole_on_request(tmp_path):
    app = App(tmp_path)
    text = "line\n" * 100
    app.vars[10] = [_v("text", repr(text)), _v("big", "[" + "1, " * 100 + "]", "list")]

    async def flow():
        await app.panel.show(1)
        rows = app.panel.variables.controls
        assert len(_texts(rows[1])) < 250
        for row in rows[1:3]:
            button = next(c for c in row.content.controls if isinstance(c, ft.IconButton))
            button.on_click(None)
        assert app.texts[0] == ("text", text)  # the text itself, not its repr
        assert app.texts[1] == ("big", app.vars[10][1]["value"])

    asyncio.run(flow())


def test_an_object_without_a_repr_shows_its_class(tmp_path):
    app = App(tmp_path)
    plain = "<forms.main_window.MainWindow object at 0x0000018C9DDD0EC0>"
    app.vars[10] = [_v("self", plain, "MainWindow", 30), _v("text", repr(plain))]

    async def flow():
        await app.panel.show(1)
        assert _rows(app.panel.variables)[1:3] == [
            "+ self MainWindow MainWindow",
            f"text {plain!r} str",
        ]

    asyncio.run(flow())


def test_resumed_while_loading(tmp_path):
    app = App(tmp_path)

    async def flow():
        app.gate = asyncio.Event()
        showing = asyncio.create_task(app.panel.show(1))
        await asyncio.sleep(0)
        app.panel.clear()
        empty = _rows(app.panel.variables)
        app.gate.set()
        await showing
        assert app.panel.stack.controls == [] and _rows(app.panel.variables) == empty
        assert await app.panel.evaluate("note") is None

    asyncio.run(flow())


def test_a_refused_request_leaves_the_item_closed(tmp_path):
    app = App(tmp_path)

    async def flow():
        await app.panel.show(1)
        del app.vars[30]
        await _click(app.panel, "self")
        assert _rows(app.panel.variables)[2] == "+ self <MainWindow> MainWindow"

    asyncio.run(flow())


def test_evaluate(tmp_path):
    app = App(tmp_path)

    async def flow():
        assert await app.panel.evaluate("note") is None  # not paused
        await app.panel.show(1)
        assert await app.panel.evaluate("note") == "note: str = 'milk'"
        assert await app.panel.evaluate("nope") is None
        assert await app.panel.evaluate("self.go") is None  # a method says nothing

    asyncio.run(flow())


def test_stack_of_an_error_without_the_debuggers_notes(tmp_path):
    app = App(tmp_path)
    app.frames = [
        _frame(1, "helper", app.main, 5),
        _frame(2, "on_click (Current frame)", app.main, 12),
        _frame(3, "[Chained Exc: 'a]\nb'] <module>", app.main, 7),
    ]

    async def flow():
        await app.panel.show(1)
        assert _rows(app.panel.stack) == [
            "helper main_window.py:5",
            "on_click main_window.py:12",
            "<module> (cause) main_window.py:7",
        ]

    asyncio.run(flow())
