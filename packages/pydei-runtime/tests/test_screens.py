"""Forms inside another one, in the same window (spec 2026-12-27-screens)."""

import asyncio
import json
import sys
import uuid
from types import SimpleNamespace

import flet as ft
import pytest
from flet.controls import context
from flet.messaging.session import Session

from pydei.runtime import dialog, run, screens, updates

CODE = """\
from pydei.runtime import {base}

log = []


class {name}({base}):
    __pydeiform__ = "{file}.pydeiform"
"""


def node(kind, name, *children, events=(), **props):
    return {
        "id": str(uuid.uuid4()),
        "type": kind,
        "name": name,
        "props": props,
        "events": {event: event.replace("on_", "when_") for event in events},
        "children": list(children),
    }


class App:
    """An app with these forms, on a real Flet page with no window. Each form writes in `log`
    its events, and `answers` has what its `on_close` returns."""

    def __init__(self, folder, monkeypatch):
        self.folder, self.log, self.answers = folder / "forms", [], {}
        self.folder.mkdir()
        monkeypatch.syspath_prepend(folder)
        monkeypatch.setattr(ft, "run", lambda main: setattr(self, "main", main))
        monkeypatch.setattr(context._app_update_behavior, "_auto_update_enabled", True)
        self.classes = {}

    def add(self, name, *children, base="Form", events=("on_load", "on_show"), **props):
        root = node(base, name, *children, events=events, **props)
        text = json.dumps({"schema_version": 1, "form": root})
        (self.folder / f"{name}.pydeiform").write_text(text, encoding="utf-8")
        code = CODE.format(base=base, name=name.title(), file=name)
        (self.folder / f"{name}.py").write_text(code, encoding="utf-8")

    def make(self, name):
        """The class of a form, with methods that write in `log`."""
        module = __import__(f"forms.{name}", fromlist=["x"])
        cls = getattr(module, name.title())

        async def when(self_, event):
            self.log.append(f"{name} {event.name.removeprefix('on_')}")
            if event.name == "on_close":
                return self.answers.get(name)

        for event in ("load", "show", "close"):
            if f"when_{event}" not in vars(cls):
                setattr(cls, f"when_{event}", when)
        return cls

    def run(self, steps, first="main"):
        for path in self.folder.glob("*.pydeiform"):
            self.make(path.stem)
        cls = self.make(first)
        init, app = cls.__init__, self

        def remember(form):
            init(form)
            app.form = form

        cls.__init__ = remember
        run(cls)

        async def main():
            conn = SimpleNamespace(pubsubhub=None, send_message=lambda message: None)
            session = Session(conn)
            self.page = session.page
            self.page.window.destroy = self.destroy
            self.destroyed = False
            session.get_page_patch()
            context._context_page.set(self.page)
            await self.main(self.page)
            await later()
            await steps(self)
            await later()

        try:
            asyncio.run(main())
        finally:
            updates.set_loop(None)
            dialog.set_page(None)

    async def destroy(self):
        self.destroyed = True

    async def close(self):
        """The X of the window. It says who was asked."""
        self.log.clear()
        await self.page.window.on_event(SimpleNamespace(type=ft.WindowEventType.CLOSE))
        await later()
        return [line for line in self.log if line.endswith("close")]


async def later():
    for _ in range(30):
        await asyncio.sleep(0)


@pytest.fixture
def app(tmp_path, monkeypatch):
    yield App(tmp_path, monkeypatch)
    for name in [m for m in sys.modules if m.split(".")[0] == "forms"]:
        del sys.modules[name]


def content(view):
    return view.control.content


def test_change_the_screen(app):
    app.add("main", node("FormView", "screen", expand=True))
    app.add("people", node("TextField", "name_field"), bgcolor="primary")
    app.add("bills")

    async def steps(app):
        main, view = app.form, app.form.screen
        assert app.log == ["main load", "main show"] and view.form is None
        people = app.make("people")()
        view.form = people
        assert people.parent_form is main and people.page is main.page
        await later()
        assert app.log[2:] == ["people load", "people show"]
        assert content(view) is people.controls[0]
        assert view.control.bgcolor == ft.Colors.PRIMARY
        people.name_field.value = "Ana"
        view.form = app.make("bills")()
        await later()
        assert people.parent_form is None and view.control.bgcolor is None
        view.form = people
        await later()
        assert people.name_field.value == "Ana"
        assert app.log[4:] == ["bills load", "bills show", "people show"]  # it loads only once
        view.form = people
        await later()
        assert len(app.log) == 7
        people.close()
        assert view.form is None and content(view) is None and not app.destroyed

    app.run(steps)


def test_what_cannot_be_a_screen(app):
    app.add("main", node("FormView", "screen"))
    app.add("ask", base="Dialog", events=())
    app.add("people", node("FormView", "inner"))

    async def steps(app):
        view = app.form.screen
        with pytest.raises(TypeError, match="screen.form: Ask is a Dialog: open it with show()"):
            view.form = app.make("ask")()
        with pytest.raises(TypeError, match=r"expected a form, got the class: use People\(\)"):
            view.form = app.make("people")
        with pytest.raises(TypeError, match="expected a form, got 3"):
            view.form = 3
        with pytest.raises(ValueError, match="screen.form: Main would be inside itself"):
            view.form = app.form
        people = view.form = app.make("people")()
        with pytest.raises(ValueError, match="inner.form: People would be inside itself"):
            people.inner.form = people

    app.run(steps)


def test_a_form_is_in_one_place(app):
    app.add("main", node("FormView", "left"), node("FormView", "right"))
    app.add("people")

    async def steps(app):
        people = app.form.left.form = app.make("people")()
        await later()
        app.form.right.form = people
        await later()
        assert app.form.left.form is None and content(app.form.left) is None
        assert app.form.right.form is people is not None

    app.run(steps)


def test_the_screens_chosen_in_the_designer(app):
    first = node("Tab", "tab1", node("FormView", "left", form="people"))
    second = node("Tab", "tab2", node("FormView", "right", form="bills"))
    app.add("main", node("TabView", "tabs", first, second))
    app.add("people")
    app.add("bills")

    async def steps(app):
        main = app.form
        assert app.log == ["main load", "main show", "people load", "people show"]
        assert main.right.form is None  # it is made when its tab opens
        main.tabs.selected_index = 1
        await later()
        assert type(main.right.form).__name__ == "Bills"
        assert app.log[4:] == ["bills load", "bills show"]
        main.tabs.control.on_change(SimpleNamespace(data="0"))  # a click in the first tab
        await later()
        assert app.log[6:] == ["people show"]
        main.left.visible = False
        await later()
        main.left.visible = True
        await later()
        assert app.log[7:] == ["people show"]

    app.run(steps)


def test_a_chosen_screen_that_fails(app, capsys):
    app.add("main", node("FormView", "a", form="gone"), node("FormView", "b", form="empty"))
    app.add("empty")
    (app.folder / "empty.py").write_text("Empty = None", encoding="utf-8")
    (app.folder / "empty.pydeiform").unlink()

    async def steps(app):
        assert app.form.a.form is app.form.b.form is None

    app.run(steps)
    error = capsys.readouterr().err
    assert error.count("No module named 'forms.gone'") == 1
    assert "empty.py does not have the class of the form" in error


def test_a_form_chosen_inside_itself(app, capsys):
    app.add("main", node("FormView", "screen", form="people"))
    app.add("people", node("FormView", "inner", form="people"))

    async def steps(app):
        assert app.form.screen.form.inner.form is None

    app.run(steps)
    assert "people would be inside itself" in capsys.readouterr().err


def test_a_screen_inside_a_screen_waits_for_its_turn(app):
    app.add("main", node("FormView", "screen", form="people"))
    app.add("people", node("FormView", "inner", form="bills"))
    app.add("bills")

    async def steps(app):
        names = ["main", "people", "bills"]
        assert app.log == [f"{name} {event}" for name in names for event in ("load", "show")]
        app.form.screen.form.close()
        assert app.form.screen.form is None

    app.run(steps)


def test_who_is_asked_before_closing(app):
    asks = ("on_close",)
    app.add("main", node("FormView", "screen"), events=asks)
    for name in ("people", "bills", "users", "left"):
        app.add(name, events=asks)

    async def steps(app):
        view = app.form.screen
        app.people = view.form = app.make("people")()
        await later()
        view.form = app.make("left")()  # not kept: what it had is gone
        await later()
        app.users = view.form = app.make("users")()
        await later()
        app.users.close()  # the user has finished with it
        app.never = app.make("users")()  # it was never on screen
        app.bills = view.form = app.make("bills")()
        await later()
        app.answers = {"main": False}
        assert await app.close() == ["bills close", "people close", "main close"]
        assert view.form is app.bills and not app.destroyed
        app.answers = {"people": False}
        assert await app.close() == ["bills close", "people close"]
        assert view.form is app.people and not app.destroyed  # the user sees which one
        app.answers = {}
        assert await app.close() == ["people close", "bills close", "main close"]
        assert app.destroyed

    app.run(steps)


def test_the_window_asks_only_when_a_form_needs_it(app):
    app.add("main", node("FormView", "screen"), events=())
    app.add("people", events=("on_close",))

    async def steps(app):
        assert not app.page.window.prevent_close
        app.form.screen.form = app.make("people")()
        await later()
        assert app.page.window.prevent_close
        assert await app.close() == ["people close"] and app.destroyed

    app.run(steps)


def test_the_buttons_of_the_screen_come_first(app):
    def buttons(name):
        return [node("Button", f"{name}_{role}", **{role: True}) for role in ("default", "cancel")]

    app.add("main", node("TextField", "search"), node("FormView", "screen"), *buttons("main"))
    app.add("people", node("TextField", "name_field"), *buttons("people"))
    app.add("bills", node("TextField", "number"))
    clicked = []

    def watch(form):
        for name, component in form.components.items():
            if component.type == "Button":

                async def on_click(e, name=name):
                    clicked.append(name)

                component.control.on_click = on_click
            elif component.type == "TextField":

                async def focus():
                    pass

                component.control.focus = focus

    async def steps(app):
        async def key(name):
            await app.page.on_keyboard_event(
                SimpleNamespace(key=name, ctrl=False, alt=False, shift=False)
            )

        main, people, bills = app.form, app.make("people")(), app.make("bills")()
        for form in (main, people, bills):
            watch(form)
        main.screen.form = people
        await later()
        await key("Escape")
        await people.name_field.control.on_submit(None)
        await main.search.control.on_submit(None)  # the field is in the form of the window
        assert clicked == ["people_cancel", "people_default", "main_default"]
        main.screen.form = bills  # with no button: the ones of the window
        await later()
        await key("Escape")
        await bills.number.control.on_submit(None)
        assert clicked[3:] == ["main_cancel", "main_default"]

    app.run(steps)


def test_a_screen_in_a_dialog(app):
    app.add("main")
    view = node("FormView", "screen", form="people", height=100)
    app.add("ask", view, base="Dialog", events=("on_load",))
    app.add("people")

    async def steps(app):
        ask = app.make("ask")()
        showing = asyncio.create_task(ask.show_async())
        await later()
        assert screens.roots == [app.form, ask]
        ask._modal._shown.set()  # as Flutter says
        ask.close(3)
        assert await showing == 3 and screens.roots == [app.form]
        assert app.log[2:] == ["ask load", "people load", "people show"]

    app.run(steps)
