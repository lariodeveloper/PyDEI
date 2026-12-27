"""The form alive in the designer (spec 2026-12-26-preview)."""

import asyncio
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import dumps, load_form, save_form
from pydei.designer import create_form, create_project, ops
from pydei.runtime import table
from pydei.studio.environment import find_runtime_dir
from pydei.studio.preview import Preview
from pydei.studio.state import StudioState


@pytest.fixture(autouse=True)
def no_screen(monkeypatch):
    monkeypatch.setattr(ft.Control, "update", lambda self: None)


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    s = StudioState(project)
    s.open_form(project.main_form)
    s.doc.form.children[0].children.clear()
    return s


def add(state, kind, **props):
    node = ops.add_component(state.doc, kind, state.doc.form.children[0].id, 0)
    node.props.update(props)
    return node


def opened(state):
    preview = Preview()
    preview.open(state.doc, state.project.root, state.form_path)
    return preview


def test_no_method_runs_and_none_is_missed(state, recwarn):
    button = add(state, "Button", default=True)
    button.events["on_click"] = "save"
    state.doc.form.events["on_load"] = "start"
    add(state, "TextField")
    form = opened(state).form
    assert form.button1.control.on_click is None
    assert not form.textfield1.control.disabled
    asyncio.run(form.textfield1.control.on_submit(None))
    assert not recwarn.list


def test_the_form_does_not_change(state):
    add(state, "TextField")
    before = dumps(state.doc)
    preview = opened(state)
    preview.form.textfield1.value = "Ana"
    preview.set_size(1024, 768)
    assert dumps(state.doc) == before
    preview.open(state.doc, state.project.root, state.form_path)
    assert preview.form.textfield1.value == ""  # each time from the form


def test_a_size_keeps_what_was_typed(state):
    add(state, "TextField")
    preview = opened(state)
    form = preview.form
    assert preview.size == (800, 600) == (int(preview.width.value), int(preview.height.value))
    preview.set_size(1024, 768)
    assert preview.form is form
    assert preview.view.inside == (1024 - 14, 768 - 38)
    assert (preview.width.value, preview.height.value) == ("1024", "768")


def test_the_limits_of_the_form(state):
    state.doc.form.props.update(min_width=500, min_height=300)
    preview = opened(state)
    preview.set_size(10, 10)
    assert preview.size == (500, 300)
    preview.width.value = "abc"
    preview.on_typed(None)
    assert preview.size == (500, 300) and preview.width.value == "500"
    preview.width.value = "640"
    preview.on_typed(None)
    assert preview.size == (640, 300)
    state.doc.form.props["resizable"] = False
    preview = opened(state)
    assert preview.width.disabled and preview.sizes.disabled and preview.grips == []


def test_pull_the_window(state):
    preview = opened(state)
    preview.view.scale = 0.5
    preview.view.on_zoom()
    assert preview.grips[0].content.content.width == 20  # 10 on the screen
    right, _, corner = preview.grips
    at = lambda x, y: SimpleNamespace(global_position=ft.Offset(x, y))  # noqa: E731
    for grip, size in ((right, (840, 600)), (corner, (880, 610))):
        grip.content.on_pan_down(at(100, 100))
        grip.content.on_pan_update(at(110, 103))
        grip.content.on_pan_end(at(120, 105))
        assert preview.size == size


def test_a_dialog(state):
    state.new_form("ask", "Dialog")
    field = ops.add_component(state.doc, "TextField", state.doc.form.id, 0)
    field.props["expand"] = True
    preview = opened(state)
    form = preview.form
    assert not any(c.visible for c in (preview.width, preview.height, preview.sizes))
    preview.set_size(500, None)
    assert preview.form is form and preview.box.width == 500
    preview.set_size(500, 400)
    assert preview.box.height == 400 and preview.form.textfield1._box.expand


def test_a_table_has_sample_rows(state):
    add(state, "Table", columns=[{"title": "Name"}])
    table = opened(state).form.table1
    assert len(table.control.rows) == 3 and table.control.list.opacity != 0.5


def test_a_chart_has_sample_data(state):
    add(state, "Chart", series=["A", "B"])
    assert len(opened(state).form.chart1.control.plot.content.groups) == 4


def test_the_keys_go_to_the_form(state):
    add(state, "Select", search=True)
    preview = opened(state)
    pressed = []

    async def press(key):
        pressed.append(key)
        return True

    try:
        table.focused = SimpleNamespace(press=press)
        asyncio.run(preview.press("Escape"))
        assert pressed == ["Escape"]
        preview.open(state.doc, state.project.root, state.form_path)
        assert table.focused is None  # not a control of the form that is gone
    finally:
        table.focused = None


def test_a_form_inside_another(state):
    folder = state.form_path.parent
    people = create_form(folder, "people")
    doc, _ = load_form(people)
    column = doc.form.children[0].id
    ops.add_component(doc, "TextField", column, 0)
    ops.add_component(doc, "FormView", column, 1).props["form"] = "main_window"
    save_form(doc, people)
    create_form(folder, "ask", "Dialog")
    chosen = {"people": "people", "gone": "gone", "none": ""}
    for name, form in chosen.items():
        add(state, "FormView", form=form).name = name
    form = opened(state).form
    inner = form.people.form
    assert inner.textfield1.type == "TextField" and inner.parent_form is form
    assert inner.formview1.control.content.value == "formview1: main_window"  # it has no end
    assert form.gone.control.content.value == "gone: gone"
    assert form.none.control.content.value == "none: the form comes from the code"


def test_menus_in_the_preview(state):
    for kind in ("MenuBar", "ContextMenu"):
        state.add(kind)
    preview = opened(state)
    assert preview.box.padding == 0
    assert isinstance(preview.form.menubar1.control, ft.MenuBar)
