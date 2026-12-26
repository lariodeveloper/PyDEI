import asyncio
import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "data"))
from main_window_ui import MainWindowUI  # noqa: E402

from pydei.runtime.components import Button, Label  # noqa: E402


class MainWindow(MainWindowUI):
    def on_button1_click(self, event):
        self.label1.value = "clicked"


def test_components_are_attributes():
    form = MainWindow()
    assert isinstance(form.label1, Label) and isinstance(form.button1, Button)
    assert form.label1.value == "Hello"
    assert set(form.components) == {"column1", "label1", "button1"}
    assert form.page is None and len(form.controls) == 1


def test_event_is_bound_to_flet_control():
    form = MainWindow()
    assert form.button1.control.on_click is not None


def test_bound_event_runs_handler():
    form = MainWindow()

    class FletEvent:
        data = None

    asyncio.run(form.button1.control.on_click(FletEvent()))
    assert form.label1.value == "clicked"


def test_missing_handler_warns():
    class NoHandler(MainWindowUI):
        pass

    with pytest.warns(UserWarning, match="on_button1_click"):
        NoHandler()


def test_no_load_event():
    assert MainWindow().load_event() is None


def test_class_without_pydeiform_fails():
    from pydei.runtime import Form

    with pytest.raises(TypeError):
        Form()


def test_a_text_area_fills_the_height_only_in_a_column(tmp_path, monkeypatch):
    from pydei.core import FormDocument, Node, save_form
    from pydei.runtime import Form

    def area(name):
        return Node(id=str(uuid.uuid4()), type="TextArea", name=name, props={"expand": True})

    row = Node(id=str(uuid.uuid4()), type="Row", name="row1", children=[area("wide")])
    root = Node(id=str(uuid.uuid4()), type="Form", name="notes", children=[area("tall"), row])
    save_form(FormDocument(schema_version=1, form=root), tmp_path / "notes.pydeiform")
    monkeypatch.setattr("inspect.getfile", lambda cls: str(tmp_path / "notes.py"))
    form = type("Notes", (Form,), {"__pydeiform__": "notes.pydeiform"})()
    assert form.tall.control.fit_parent_size and not form.wide.control.fit_parent_size


@pytest.fixture
def tabs_form(tmp_path, monkeypatch):
    from pydei.core import FormDocument, Node, save_form
    from pydei.runtime import Form

    def node(kind, name, *children, **extra):
        return Node(id=str(uuid.uuid4()), type=kind, name=name, children=list(children), **extra)

    events = {"on_change": "on_tabs"}
    button = node("Button", "ok", props={"left": 4})
    page = node("Tab", "first", node("Stack", "stack", button), node("Label", "title"))
    tabs = node("TabView", "tabs", page, node("Tab", "second"), events=events)
    root = node("Form", "tabbed", tabs)
    save_form(FormDocument(schema_version=1, form=root), tmp_path / "tabbed.pydeiform")
    monkeypatch.setattr("inspect.getfile", lambda cls: str(tmp_path / "tabbed.py"))

    class Tabbed(Form):
        __pydeiform__ = "tabbed.pydeiform"
        seen = ()

        async def on_tabs(self, event):
            self.seen += (event.data, event.sender.selected_index)

    return Tabbed()


def test_change_of_tab(tabs_form):
    from types import SimpleNamespace

    form = tabs_form
    pages = [form.first._box, form.second._box]

    def flet_changes(index):
        asyncio.run(form.tabs.control.on_change(SimpleNamespace(data=index)))

    flet_changes(1)
    assert form.seen == (1, 1) and [p.visible for p in pages] == [False, True]
    form.tabs.selected_index = 0
    assert [p.visible for p in pages] == [True, False]
    flet_changes(0)  # Flet tells about the change made by the code too
    assert form.seen == (1, 1)
    form.tabs.selected_index = 5
    assert form.tabs.selected_index == 1
    assert repr(form.tabs) == "TabView(name='tabs', selected_index=1)"


def test_properties_from_the_container(tabs_form):
    ok = tabs_form.ok
    ok.left, ok.top = None, 12
    assert (ok._box.left, ok._box.top, ok.top) == (None, 12, 12)
    assert "top" in dir(ok) and "top=12" in repr(ok)
    with pytest.raises(AttributeError, match="title has no property 'top' in a Tab"):
        tabs_form.title.top = 1
    with pytest.raises(AttributeError):
        _ = tabs_form.title.top
    with pytest.raises(AttributeError, match="ok has no property 'column_span' in a Stack"):
        ok.column_span = 2
