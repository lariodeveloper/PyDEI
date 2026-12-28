import asyncio
import uuid
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import FormDocument, Node, save_form
from pydei.runtime import (
    Dialog,
    Form,
    confirm,
    confirm_async,
    dialog,
    run,
    select_field,
    show_message_async,
    table,
    updates,
)


def node(type_, name, children=(), events=None, **props):
    return Node(
        id=str(uuid.uuid4()),
        type=type_,
        name=name,
        props=props,
        children=list(children),
        events=events or {},
    )


OK = {"text": "OK", "default": True, "result": "ok"}


@pytest.fixture
def make(tmp_path, monkeypatch):
    """An instance of a form with these components."""
    monkeypatch.setattr("inspect.getfile", lambda cls: str(tmp_path / "x.py"))

    def make(*children, base=Dialog, events=None, props=None, **methods):
        root = node(base.__name__, "ask", children, events, **(props or {}))
        save_form(FormDocument(schema_version=1, form=root), tmp_path / "ask.pydeiform")
        return type("Ask", (base,), {"__pydeiform__": "ask.pydeiform", **methods})()

    return make


class FakePage:
    """Shows and closes dialogs at once, as the client does later."""

    def __init__(self):
        self.shown = []

    def show_dialog(self, alert):
        self.shown.append(alert)
        alert.open = True

        def update():
            assert not alert.open
            alert.on_dismiss(None)

        alert.update = update
        alert.content.on_size_change(None)


@pytest.fixture
def page(monkeypatch):
    page = FakePage()
    monkeypatch.setattr(dialog, "_page", page)
    monkeypatch.setattr(dialog, "_open", [])
    monkeypatch.setattr(updates, "_loop", None)
    return page


async def later(turns=5):
    for _ in range(turns):
        await asyncio.sleep(0)


def key(name, form=None):
    return dialog.on_key(SimpleNamespace(key=name, ctrl=False, alt=False, shift=False), form)


def test_result_of_a_button(make, page):
    ask = make(node("TextField", "name"), node("Button", "ok", **OK), node("Button", "no"))

    async def main():
        task = asyncio.create_task(ask.show_async())
        await later()
        assert ask.page is page and page.shown[0].modal
        with pytest.raises(RuntimeError, match="already open"):
            await ask.show_async()
        await ask.no.control.on_click(None)  # neither a result nor the Esc button
        assert not task.done()
        await ask.ok.control.on_click(None)
        assert await task == "ok"
        assert not page.shown[0].open
        ask.close("late")  # nothing is waiting
        task = asyncio.create_task(ask.show_async())  # again
        await later()
        ask.close({"any": "value"})
        assert await task == {"any": "value"}

    asyncio.run(main())


def test_show_from_a_def_method(make, page):
    ask = make(node("Button", "ok", **OK))

    async def main():
        updates.set_loop(asyncio.get_running_loop())
        task = asyncio.create_task(asyncio.to_thread(ask.show))
        while not dialog._open:
            await asyncio.sleep(0.01)
        await asyncio.to_thread(ask.close, 3)
        assert await task == 3
        with pytest.raises(RuntimeError, match=r"await \.\.\.show_async\(\)"):
            ask.show()
        with pytest.raises(RuntimeError, match=r"await \.\.\.confirm_async\(\)"):
            confirm("Sure?")

    asyncio.run(main())


def test_no_app(make, monkeypatch):
    monkeypatch.setattr(dialog, "_page", None)
    monkeypatch.setattr(updates, "_loop", None)
    ask = make()
    with pytest.raises(RuntimeError, match="only while an app is running"):
        ask.show()
    with pytest.raises(RuntimeError, match="only while an app is running"):
        asyncio.run(ask.show_async())
    with pytest.raises(TypeError, match="Ask is a Dialog"):
        run(type(ask))


def test_on_click_comes_before_the_result(make, page):
    seen = []

    async def check(self, event):
        seen.append(self.name.value)
        if not self.name.value:
            raise ValueError("empty")

    ok = node("Button", "ok", events={"on_click": "check"}, **OK)
    ask = make(node("TextField", "name"), ok, check=check)
    ask.name.control.focus = lambda: asyncio.sleep(0)

    async def main():
        ask_task = asyncio.create_task(ask.show_async())
        await later()
        ask.page = None  # the error only goes to the console
        await ask.name.control.on_submit(None)  # Enter
        assert seen == [""] and not ask_task.done()
        ask.name.value = "Ana"
        await ask.name.control.on_submit(None)
        assert await ask_task == "ok"

    asyncio.run(main())


@pytest.mark.parametrize(
    ("props", "closes"),
    [({"cancel": True}, True), ({"cancel": True, "disabled": True}, False), ({}, True)],
)
def test_escape(make, page, props, closes):
    ask = make(node("Button", "no", **props))

    async def main():
        task = asyncio.create_task(ask.show_async())
        await later()
        await key("Escape")
        await later()
        assert task.done() is closes
        if closes:
            assert await task is None
        else:
            task.cancel()

    asyncio.run(main())


def test_a_cancel_button_with_a_method_decides(make, page):
    async def on_no(self, event):
        pass

    button = node("Button", "no", events={"on_click": "on_no"}, cancel=True)
    ask = make(button, on_no=on_no)

    async def main():
        task = asyncio.create_task(ask.show_async())
        await later()
        await key("Escape")
        await later()
        assert not task.done()
        ask.close()
        assert await task is None

    asyncio.run(main())


def test_escape_that_closes_a_menu(make, page):
    ask = make(node("Select", "city", options=["SP"]))
    select = ask.city.control

    async def main():
        task = asyncio.create_task(ask.show_async())
        await later()
        select.on_focus(None)
        select.on_click(None)
        select.on_blur(None)
        assert select_field.open_menu is select
        await key("Escape")
        await later()
        assert not task.done()
        select.on_focus(None)
        select.on_blur(None)  # the focus goes on
        await key("Escape")
        assert await task is None

    asyncio.run(main())


def test_keys_go_to_the_dialog_on_top(make, page):
    clicked = []

    async def on_ok(self, event):
        clicked.append(self)

    def button():
        return node("Button", "ok", events={"on_click": "on_ok"}, default=True, cancel=True)

    main_form = make(button(), base=Form, on_ok=on_ok)
    ask = make(button(), on_ok=on_ok)

    async def main():
        await key("Escape", main_form)
        assert clicked == [main_form]
        task = asyncio.create_task(ask.show_async())
        await later()
        await key("Escape", main_form)
        assert clicked == [main_form, ask]
        question = asyncio.create_task(confirm_async("Sure?"))
        await later()
        await key("Escape", main_form)
        assert await question is False and len(clicked) == 2
        ask.close()
        await task

    asyncio.run(main())


def test_enter_in_a_table(make, page, monkeypatch):
    clicked = []

    async def on_ok(self, event):
        clicked.append("ok")

    columns = [{"title": "Name"}]
    button = node("Button", "ok", events={"on_click": "on_ok"}, default=True)
    form = make(node("Table", "people", columns=columns), button, base=Form, on_ok=on_ok)
    asyncio.run(key("Enter", form))
    assert clicked == []  # the control with the focus has it
    monkeypatch.setattr(table, "focused", form.people.control)
    asyncio.run(key("Enter", form))
    assert clicked == ["ok"]


def test_a_hidden_button_is_not_clicked(make, page):
    clicked = []

    async def on_ok(self, event):
        clicked.append(1)

    button = node("Button", "ok", events={"on_click": "on_ok"}, default=True)
    form = make(node("Column", "box", [button]), node("TextField", "t"), base=Form, on_ok=on_ok)
    asyncio.run(form.t.control.on_submit(None))
    assert clicked == [1]
    form.ok.visible = False
    asyncio.run(form.t.control.on_submit(None))
    assert clicked == [1]


def test_first_focus(make, page):
    async def focus_of(ask):
        task = asyncio.create_task(ask.show_async())
        await later()
        found = [n for n, c in ask.components.items() if getattr(c.control, "autofocus", False)]
        ask.close()
        await task
        return found

    buttons = [node("Button", "no"), node("Button", "ok", **OK)]
    off = node("TextField", "off", disabled=True)
    fields = [node("TextField", "a"), node("TextField", "b")]
    assert asyncio.run(focus_of(make(*buttons))) == ["ok"]
    assert asyncio.run(focus_of(make(off, *fields, *buttons))) == ["a"]
    chosen = node("TextField", "c", autofocus=True)
    assert asyncio.run(focus_of(make(*fields, chosen))) == ["c"]
    assert asyncio.run(focus_of(make(node("Label", "x")))) == []


def test_on_load(make, page):
    async def fill(self, event):
        self.name.value = event.name

    ask = make(node("TextField", "name"), events={"on_load": "fill"}, fill=fill)

    async def main():
        task = asyncio.create_task(ask.show_async())
        await later()
        assert ask.name.value == "on_load"
        ask.close()
        await task

    asyncio.run(main())


def test_the_box(make, page):
    grows = node("TextField", "name", expand=True)
    ask = make(grows, props={"title": "Edit", "bgcolor": "primary"})
    [box] = ask.controls
    title, body = box.content.controls
    assert title.value == "Edit" and body.controls[0] is ask.name._box
    assert (box.width, box.height, ask.name._box.expand) == (400, None, None)

    async def main():
        task = asyncio.create_task(ask.show_async())
        await later()
        ask.close()
        await task

    asyncio.run(main())
    assert page.shown[0].bgcolor == ft.Colors.PRIMARY and page.shown[0].scrollable
    ask = make(node("TextField", "name", expand=True), props={"height": 300})
    [body] = ask.controls[0].content.controls  # no title
    assert body.expand and ask.name._box.expand and ask.controls[0].height == 300


def test_messages(page):
    async def answer(call, click):
        task = asyncio.create_task(call)
        await later()
        box = page.shown[-1].content
        *texts, row = box.content.controls
        assert row.controls[0].autofocus
        await row.controls[click].on_click(None)
        return [t.value for t in texts], [b.content for b in row.controls], await task

    async def main():
        assert await answer(show_message_async("Saved"), 0) == (["Saved"], ["OK"], None)
        asked = await answer(confirm_async("Delete Ana?", "Customers"), 0)
        assert asked == (["Customers", "Delete Ana?"], ["OK", "Cancel"], True)
        assert (await answer(confirm_async("Delete?"), 1))[2] is False

    asyncio.run(main())


def test_enter_keeps_the_field_unless_the_dialog_closes(make, page):
    focused = []

    async def focus():
        focused.append(1)

    async def check(self, event):
        if self.name.value:
            self.close("ok")

    button = node("Button", "ok", events={"on_click": "check"}, default=True)
    ask = make(node("TextField", "name"), button, check=check)
    ask.name.control.focus = focus

    async def main():
        task = asyncio.create_task(ask.show_async())
        await later()
        await ask.name.control.on_submit(None)
        assert focused == [1]
        ask.name.value = "Ana"
        await ask.name.control.on_submit(None)
        assert await task == "ok" and focused == [1]

    asyncio.run(main())


def test_corners_of_a_dialog(make, page):
    async def shape_of(**props):
        ask = make(node("Label", "x"), props=props)
        waiting = asyncio.create_task(ask.show_async())
        await later()
        ask.close()
        await waiting
        return page.shown[-1].shape

    assert asyncio.run(shape_of()).radius == 28  # of Material
    assert asyncio.run(shape_of(border_radius=0)).radius == 0


def test_enter_is_not_for_a_table_that_is_hidden(make, page, monkeypatch):
    opened = []

    async def on_open(self, event):
        opened.append(event.data)

    people = node("Table", "people", columns=[{"title": "Name"}], events={"on_open": "on_open"})
    form = make(people, base=Form, on_open=on_open)
    form.people.rows = [["Ana"]]
    form.people.selected_index = 0
    monkeypatch.setattr(table, "focused", form.people.control)
    asyncio.run(key("Enter", form))
    assert opened == [0]
    form.people.control.visible = False
    asyncio.run(key("Enter", form))
    assert opened == [0]
