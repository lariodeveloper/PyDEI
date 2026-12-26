"""`expand` on the design canvas (spec 2026-12-24-inspector-redesign)."""

import asyncio

import flet as ft
import pytest

from pydei.designer import create_project, ops
from pydei.studio.design_area import build_design_area
from pydei.studio.environment import find_runtime_dir
from pydei.studio.state import StudioState


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    s = StudioState(project)
    s.open_form(project.main_form)
    return s


def frames(control, found):
    """The box around each draggable component, by component id."""
    content = getattr(control, "content", None)
    if isinstance(content, ft.Draggable):
        found[str(content.data).removeprefix("move:")] = control
    for child in [content, *(getattr(control, "controls", None) or [])]:
        if isinstance(child, ft.Control):
            frames(child, found)
    return found


@pytest.mark.parametrize(
    ("parent", "props", "fits"),
    [
        ("Column", {"expand": True}, True),
        ("Column", {}, False),  # a column in a column has no height limit
        ("Column", {"expand": True, "scroll": True}, False),
        ("Row", {}, True),
        ("Row", {"wrap": True}, False),
    ],
)
def test_expand_only_where_it_fits(state, parent, props, fits):
    column = state.doc.form.children[0]
    ops.set_prop(state.doc, column.id, "expand", True)
    box = ops.add_component(state.doc, parent, column.id, 0)
    for name, value in props.items():
        ops.set_prop(state.doc, box.id, name, value)
    label = ops.add_component(state.doc, "Label", box.id, 0)
    ops.set_prop(state.doc, label.id, "expand", True)
    area = build_design_area(state, None)
    state.select(None)
    found = frames(area, {})
    assert bool(found[label.id].expand) is fits
    assert found[column.id].expand


def test_a_column_in_a_row_takes_the_height_of_the_row(state):
    column = state.doc.form.children[0]
    row = ops.add_component(state.doc, "Row", column.id, 0)
    inner = ops.add_component(state.doc, "Column", row.id, 0)
    label = ops.add_component(state.doc, "Label", inner.id, 0)
    for node in (column, label):
        ops.set_prop(state.doc, node.id, "expand", True)
    area = build_design_area(state, None)
    state.select(None)
    assert not frames(area, {})[label.id].expand  # the row itself has no height limit
    ops.set_prop(state.doc, row.id, "expand", True)
    state.select(None)
    assert frames(area, {})[label.id].expand


def drawn(control, kind):
    """The first control of a type in the canvas."""
    for child in [getattr(control, "content", None), *(getattr(control, "controls", None) or [])]:
        if isinstance(child, kind):
            return child
        if isinstance(child, ft.Control) and (found := drawn(child, kind)):
            return found
    return None


def ancestors(control, target):
    """The controls around `target`, or an empty list."""
    for child in [getattr(control, "content", None), *(getattr(control, "controls", None) or [])]:
        if child is target:
            return [control]
        if isinstance(child, ft.Control) and (found := ancestors(child, target)):
            return [control, *found]
    return []


def test_canvas_controls_take_no_focus(state):
    """Tab in the Inspector must not go to a control that the next change redraws."""
    column = state.doc.form.children[0]
    button = ops.add_component(state.doc, "Button", column.id, 0)
    ops.add_component(state.doc, "TextField", column.id, 1)
    area = build_design_area(state, None)
    state.select(None)
    assert drawn(area, ft.TextField).can_request_focus is False
    assert drawn(area, ft.Button).disabled
    assert drawn(area, ft.Button).style is not None  # still looks enabled
    ops.set_prop(state.doc, button.id, "disabled", True)
    state.select(None)
    assert drawn(area, ft.Button).disabled
    assert drawn(area, ft.Button).style is None


def test_canvas_keeps_the_style_of_a_button(state):
    button = ops.add_component(state.doc, "Button", state.doc.form.children[0].id, 0)
    for name, value in {"padding": 30, "color": "error", "autofocus": True}.items():
        ops.set_prop(state.doc, button.id, name, value)
    area = build_design_area(state, None)
    state.select(None)
    style = drawn(area, ft.Button).style
    assert style.padding.left == 30
    assert style.color == {ft.ControlState.DISABLED: ft.Colors.ERROR}
    assert drawn(area, ft.Button).autofocus is False


def test_an_invisible_component_is_faded(state):
    label = ops.add_component(state.doc, "Label", state.doc.form.children[0].id, 0)
    ops.set_prop(state.doc, label.id, "visible", False)
    area = build_design_area(state, None)
    state.select(None)
    assert frames(area, {})[label.id].opacity == 0.4
    text = drawn(area, ft.Text)
    assert text.value == "Label"
    assert all(c.visible for c in ancestors(area, text))


def test_a_disabled_container_can_still_be_used(state):
    column = state.doc.form.children[0]
    ops.set_prop(state.doc, column.id, "disabled", True)
    ops.add_component(state.doc, "Button", column.id, 0)
    ops.add_component(state.doc, "TextField", column.id, 1)
    area = build_design_area(state, None)
    state.select(None)
    field = drawn(area, ft.TextField)
    assert field.disabled
    assert not any(c.disabled for c in ancestors(area, field))
    assert drawn(area, ft.Button).style is None  # grey, as in the app


def test_background_of_the_form(state):
    ops.set_prop(state.doc, state.doc.form.id, "bgcolor", "primary_container")
    area = build_design_area(state, None)
    state.select(None)
    assert area.content.controls[0].content.bgcolor == ft.Colors.PRIMARY_CONTAINER


def test_click_selects_at_once_and_a_second_one_opens_the_event(state):
    button = ops.add_component(state.doc, "Button", state.doc.form.children[0].id, 0)
    opened = []

    async def on_event_method(*args):
        opened.append(args)

    area = build_design_area(state, on_event_method)
    state.select(None)

    def click():
        frame = frames(area, {})[button.id]  # each click redraws the canvas
        detector = drawn(frame, ft.GestureDetector)
        assert detector.on_double_tap is None  # it would delay on_tap
        asyncio.run(detector.on_tap(None))

    click()
    assert state.selected_id == button.id and opened == []
    click()
    assert opened == [(button.id, "on_click", f"on_{button.name}_click", False)]


def test_saving_a_changed_form_tells_who_runs_it(state):
    saved = []
    state.on_saved = saved.append
    state.save()  # nothing changed on the disk
    assert saved == []
    ops.add_component(state.doc, "Label", state.doc.form.children[0].id, 0)
    state.save()
    assert saved == [state.form_path]


def draw(state, kind, control, **props):
    """The control of a component in the canvas, as the only one in the first column."""
    column = state.doc.form.children[0]
    column.children.clear()
    node = ops.add_component(state.doc, kind, column.id, 0)
    node.props.update(props)
    area = build_design_area(state, None)
    return drawn(area, control)


def test_check_box_in_the_canvas(state):
    disabled = ft.ControlState.DISABLED
    check = draw(state, "CheckBox", ft.Checkbox, value=True, autofocus=True)
    assert check.disabled and not check.autofocus  # no focus, but it looks enabled
    assert check.fill_color == {disabled: ft.Colors.PRIMARY}
    check = draw(state, "CheckBox", ft.Checkbox)
    assert check.border_side[disabled].color == ft.Colors.ON_SURFACE_VARIANT
    assert draw(state, "CheckBox", ft.Checkbox, disabled=True).fill_color is None


def test_select_in_the_canvas(state):
    props = {"options": ["SP", "RJ"], "hint": "State", "color": "error", "size": 20}
    select = draw(state, "Select", ft.DropdownM2, **props)
    assert select.options == [] and select.hint_text == "State"
    field = draw(state, "Select", ft.TextField, value="RJ", **props)
    assert (field.value, field.color, field.text_size) == ("RJ", ft.Colors.ERROR, 20)
    assert not field.can_request_focus


def test_text_area_in_the_canvas(state):
    assert not draw(state, "TextArea", ft.TextField).fit_parent_size
    assert draw(state, "TextArea", ft.TextField, expand=True).fit_parent_size
    state.doc.form.children[0].props["scroll"] = True  # no height to share
    assert not draw(state, "TextArea", ft.TextField, expand=True).fit_parent_size


def test_image_in_the_canvas(state):
    logo = state.project.root / "src/assets/logo.png"
    logo.touch()
    assert draw(state, "Image", ft.Image, src="logo.png").src == str(logo)
    for src in ("", "gone.png", "https://example.com/a.png", str(logo)):
        assert draw(state, "Image", ft.Image, src=src) is None
        assert draw(state, "Image", ft.Icon, src=src).icon == ft.Icons.IMAGE_OUTLINED
