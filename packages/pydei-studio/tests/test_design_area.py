"""`expand` on the design canvas (spec 2026-12-24-inspector-redesign)."""

import asyncio
from datetime import date
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.designer import create_project, ops
from pydei.runtime.chart import ChartView
from pydei.runtime.table import TableView
from pydei.studio.canvas_view import CanvasView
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


def test_a_size_is_also_a_limit(state):
    column = state.doc.form.children[0]
    for size, expected in ((None, None), (90, True)):
        column.children.clear()
        inner = ops.add_component(state.doc, "Column", column.id, 0)
        column.props.pop("expand", None)
        ops.set_prop(state.doc, inner.id, "height", size)
        label = ops.add_component(state.doc, "Label", inner.id, 0)
        ops.set_prop(state.doc, label.id, "expand", True)
        assert frames(build_design_area(state, None), {})[label.id].expand is expected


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
    text = drawn(form_of(area), ft.Text)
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
    assert drawn(form_of(area), ft.Stack).controls[0].bgcolor == ft.Colors.PRIMARY_CONTAINER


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
    return drawn(form_of(area), control)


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


def test_radio_group_in_the_canvas(state):
    disabled = ft.ControlState.DISABLED
    props = {"options": ["SP", "RJ"], "value": "RJ", "autofocus": True}
    field = draw(state, "RadioGroup", ft.RadioGroup, **props)
    assert all(r.disabled and not r.autofocus for r in field.radios)
    colors = [r.fill_color[disabled] for r in field.radios]
    assert colors == [ft.Colors.ON_SURFACE_VARIANT, ft.Colors.PRIMARY]
    assert texts(field) == ["", "SP", "RJ"]
    field = draw(state, "RadioGroup", ft.RadioGroup, horizontal=True, **props)
    assert texts(field) == ["", "SP", "RJ"]
    field = draw(state, "RadioGroup", ft.RadioGroup, disabled=True, **props)
    assert field.radios[0].fill_color is None


def test_a_progress_bar_does_not_move_in_the_canvas(state):
    assert draw(state, "ProgressBar", ft.ProgressBar, indeterminate=True).value is not None
    assert draw(state, "ProgressBar", ft.ProgressBar, value=50).value == 0.5


def test_text_area_in_the_canvas(state):
    assert not draw(state, "TextArea", ft.TextField).fit_parent_size
    assert draw(state, "TextArea", ft.TextField, expand=True).fit_parent_size
    state.doc.form.children[0].props["scroll"] = True  # no height to share
    assert not draw(state, "TextArea", ft.TextField, expand=True).fit_parent_size


def test_image_in_the_canvas(state):
    logo = state.project.root / "src/assets/logo.png"
    logo.parent.mkdir()
    logo.touch()
    assert draw(state, "Image", ft.Image, src="logo.png").src == str(logo)
    for src in ("", "gone.png", "https://example.com/a.png", str(logo)):
        assert draw(state, "Image", ft.Image, src=src) is None
        assert draw(state, "Image", ft.Icon, src=src).icon == ft.Icons.IMAGE_OUTLINED


# Drop and layouts (spec 2026-12-26-layout-components)


def form_of(area):
    """The form in the canvas, without the window around it."""
    found = drawn(drawn(area, ft.DragTarget), ft.DragTarget)  # the first is for the handles
    return ancestors(area, found)[-1]


class Canvas:
    """Drags over the canvas, with a size for each component."""

    def __init__(self, state, **sizes):
        self.state, self.names = state, {n.name: n for n in state.doc.iter_nodes()}
        self.view = CanvasView()
        self.area = build_design_area(state, None, view=self.view)
        for name, size in sizes.items():
            self.stack(name).on_size_change(SimpleNamespace(width=size[0], height=size[1]))

    def frame(self, name):
        node = self.names[name]
        if node is self.state.doc.form:
            return form_of(self.area)
        return frames(self.area, {})[node.id].content.content

    def stack(self, name):
        content = self.frame(name).content
        return content.content if isinstance(content, ft.DragTarget) else content

    def mark(self, name):
        """The side of a component with the line, "all", or None."""
        mark = self.stack(name).controls[-1]
        if not mark.visible:
            return None
        sides = [s for s in ("left", "top", "right", "bottom") if getattr(mark, s) is None]
        return (
            {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}[sides[0]]
            if sides
            else "all"
        )

    def event(self, what, x, y):
        data = f"move:{self.names[what].id}" if what in self.names else f"new:{what}"
        src = SimpleNamespace(data=data)
        return SimpleNamespace(src=src, local_position=ft.Offset(x, y))

    def move(self, what, over, x=0, y=0):
        self.frame(over).content.on_move(self.event(what, x, y))

    def drop(self, what, over, x=0, y=0):
        target = self.frame(over).content
        target.on_move(self.event(what, x, y))
        target.on_accept(self.event(what, x, y))


@pytest.fixture(autouse=True)
def no_screen(monkeypatch):
    monkeypatch.setattr(ft.Control, "update", lambda self: None)
    monkeypatch.setattr("pydei.studio.design_area.GRABBED", {})


def fill(state, *types, parent=None):
    """Put new components in a container, by default the first column without its own."""
    parent = parent or state.doc.form.children[0]
    parent.children.clear()
    return [ops.add_component(state.doc, t, parent.id, i) for i, t in enumerate(types)]


def names(node):
    return [child.name for child in node.children]


def test_the_half_under_the_mouse_decides(state):
    fill(state, "Label", "Button")
    column = state.doc.form.children[0]
    canvas = Canvas(state, label1=(50, 20), button1=(60, 40))
    canvas.move("Image", "button1", y=10)
    assert canvas.mark("button1") == "top"
    canvas.move("Image", "button1", y=30)
    assert canvas.mark("button1") == "bottom"
    canvas.move("Image", "label1", y=5)
    assert (canvas.mark("button1"), canvas.mark("label1")) == (None, "top")
    canvas.frame("label1").content.on_leave(None)
    assert canvas.mark("label1") is None
    canvas.drop("Image", "label1", y=15)
    assert names(column) == ["label1", "image1", "button1"]
    assert state.selected == [column.children[1].id]


def test_the_mouse_and_not_the_corner(state):
    fill(state, "Label", "Button")
    canvas = Canvas(state, label1=(50, 20), button1=(60, 40))
    hover = SimpleNamespace(local_position=ft.Offset(0, 30))
    canvas.frame("button1").on_hover(hover)
    canvas.move("button1", "label1", y=-15)  # held 30 pixels below its corner
    assert canvas.mark("label1") == "bottom"


def test_side_by_side_in_a_row_and_a_grid(state):
    for kind in ("Row", "Grid"):
        [box] = fill(state, kind)
        fill(state, "Label", "Button", parent=box)
        canvas = Canvas(state, label1=(50, 20), button1=(60, 40))
        canvas.move("Image", "label1", x=10, y=19)
        assert canvas.mark("label1") == "left"
        canvas.drop("Image", "label1", x=40)
        assert names(box) == ["label1", "image1", "button1"]


def test_free_space(state):
    fill(state, "Label", "Button")
    column = state.doc.form.children[0]
    canvas = Canvas(state, label1=(50, 20), button1=(60, 40), column1=(400, 300))
    for y, name, side in (
        (5, "label1", "top"),
        (15, "label1", "bottom"),
        (25, "button1", "top"),
        (200, "button1", "bottom"),
    ):
        canvas.move("Image", "column1", x=300, y=y)
        assert canvas.mark(name) == side
    ops.set_prop(state.doc, column.id, "alignment", "center")  # only Flutter knows the places
    canvas = Canvas(state, label1=(50, 20), button1=(60, 40), column1=(400, 300))
    canvas.move("Image", "column1", y=200)
    assert canvas.mark("button1") == "bottom"
    canvas.move("Image", "button1", y=5)
    canvas.move("Image", "column1", y=200)
    assert canvas.mark("button1") == "top"  # the last one pointed at


def test_beside_a_short_container(state):
    row, _ = fill(state, "Row", "TabView")
    canvas = Canvas(state, row1=(60, 40), tabview1=(60, 100))
    canvas.move("Image", "column1", x=300, y=20)
    assert canvas.mark("row1") == "all"
    canvas.move("Image", "column1", x=300, y=3)
    assert canvas.mark("row1") == "top"
    canvas.move("Image", "column1", x=300, y=100)
    assert canvas.mark("tab1") == "all"
    canvas.drop("Image", "column1", x=300, y=20)
    assert names(row) == ["image1"]


def test_an_empty_container(state):
    column = state.doc.form.children[0]
    canvas = Canvas(state)
    canvas.move("Image", "column1")
    assert canvas.mark("column1") == "all"
    canvas.drop("Image", "column1")
    assert names(column) == ["image1"]


def test_beside_a_full_container(state):
    [row] = fill(state, "Row")
    fill(state, "Label", parent=row)
    canvas = Canvas(state)
    top, bottom = [c for c in canvas.stack("row1").controls if isinstance(c.content, ft.DragTarget)]
    assert (top.height, top.bottom, bottom.top) == (6, None, None)
    top.content.on_move(canvas.event("Image", 0, 0))
    assert canvas.mark("row1") == "top"
    bottom.content.on_accept(canvas.event("Image", 0, 0))
    assert names(state.doc.form.children[0]) == ["row1", "image1"]


def test_nothing_changes_the_size(state):
    fill(state, "Label", "Row")
    canvas = Canvas(state)
    state.select(canvas.names["row1"].id)
    for name in ("label1", "row1"):
        first, *over = canvas.stack(name).controls
        assert first.left is None
        assert all((c.left, c.right) != (None, None) for c in over)  # they take no space


def test_drop_in_a_stack(state):
    [stack] = fill(state, "Stack")
    ops.set_props(state.doc, "padding", {stack.id: 5})
    canvas = Canvas(state)
    hover = SimpleNamespace(local_position=ft.Offset(8, 3))
    canvas.frame("stack1").on_hover(hover)
    canvas.drop("Label", "stack1", x=45, y=25.4)
    [label] = stack.children
    assert label.props == {"left": 40, "top": 20}
    canvas = Canvas(state)
    frame = frames(canvas.area, {})[label.id]
    assert (frame.left, frame.top, frame.right) == (40, 20, None)
    assert not isinstance(canvas.frame("label1").content, ft.DragTarget)  # the Stack takes it
    canvas.drop("label1", "stack1", x=15, y=35)
    assert label.props == {"left": 10, "top": 30}
    state.undo()
    assert state.doc.form.children[0].children[0].children[0].props["left"] == 40


def test_a_container_in_a_stack_uncovers_it(state):
    [stack] = fill(state, "Stack")
    ops.add_component(state.doc, "Column", stack.id, 0, (5, 5))
    canvas = Canvas(state, column2=(90, 30))
    drag = frames(canvas.area, {})[canvas.names["column2"].id].content
    drag.on_drag_start(None)
    assert (drag.content_when_dragging.width, drag.content_when_dragging.height) == (90, 30)


def test_drop_where_it_was(state):
    fill(state, "Row")
    errors = []
    state.on_error = errors.append
    canvas = Canvas(state)
    canvas.drop("row1", "row1")
    assert errors == [] and not state.dirty
    [view] = fill(state, "TabView")
    canvas = Canvas(state)
    canvas.drop("tab1", "column1")
    assert errors == ["Tab cannot be in a Column"]


def test_tabs_in_the_canvas(state):
    [view] = fill(state, "TabView")
    first, second = view.children
    canvas = Canvas(state)

    def pages():
        tabs = drawn(canvas.area, ft.Tabs)
        assert tabs.selected_index == [p.visible for p in tabs.content.controls[1:]].index(True)
        return tabs.content.controls

    bar, *shown = pages()
    assert [t.label for t in bar.tabs] == ["Tab 1", "Tab 2"]
    asyncio.run(bar.on_click(SimpleNamespace(data=1)))
    assert state.selected == [second.id] and [p.visible for p in pages()[1:]] == [False, True]
    canvas.drop("Label", "tabview1")  # on the bar: it goes to the tab on screen
    assert names(second) == ["label1"] and "selected_index" not in view.props
    state.select(first.id)
    assert pages()[1].visible
    state.select(second.children[0].id)  # from the tree
    assert pages()[2].visible


def test_a_grid_needs_a_width(state):
    [row] = fill(state, "Row")
    [grid] = fill(state, "Grid", parent=row)
    ops.add_component(state.doc, "Label", grid.id, 0)

    def drawn_grid():
        return drawn(build_design_area(state, None), ft.ResponsiveRow)

    assert drawn_grid() is None
    for name, value in (("width", 200), ("expand", True)):
        ops.set_prop(state.doc, grid.id, name, value)
        assert drawn_grid().controls[0].col == 1
        ops.set_prop(state.doc, grid.id, name, None if name == "width" else False)


@pytest.mark.parametrize(
    ("props", "fits"),
    [({}, True), ({"left": 5}, False), ({"left": 5, "right": 5}, True), ({"width": 90}, True)],
)
def test_the_width_of_a_grid_in_a_stack(state, props, fits):
    [stack] = fill(state, "Stack")
    [grid] = fill(state, "Grid", parent=stack)
    grid.props.update(props)
    assert (drawn(build_design_area(state, None), ft.ResponsiveRow) is not None) is fits


def test_a_tab_fills_only_a_tab_view_with_a_height(state):
    [view] = fill(state, "TabView")
    [label] = fill(state, "Label", parent=view.children[0])
    ops.set_prop(state.doc, label.id, "expand", True)
    assert not frames(build_design_area(state, None), {})[label.id].expand
    ops.set_prop(state.doc, view.id, "height", 200)
    assert frames(build_design_area(state, None), {})[label.id].expand


def texts(control):
    found = [control.value] if isinstance(control, ft.Text) else []
    for child in [getattr(control, "content", None), *(getattr(control, "controls", None) or [])]:
        if isinstance(child, ft.Control):
            found += texts(child)
    return found


def test_the_place_of_a_form_in_the_canvas(state):
    [view] = fill(state, "FormView")
    assert view.props == {"expand": True}

    def shown():
        return texts(form_of(build_design_area(state, None)))

    assert shown() == ["formview1: the form comes from the code"]
    ops.set_prop(state.doc, view.id, "form", "people")
    assert shown() == ["formview1: people"]


def test_a_table_in_the_canvas(state):
    [table] = fill(state, "Table")

    def shown():
        return texts(form_of(build_design_area(state, None)))

    assert "table1: add its columns in the Inspector" in shown()
    ops.set_prop(state.doc, table.id, "columns", [{"title": "Name"}, {"title": ""}])
    *rows, _ = shown()  # and the pages, not visible
    assert rows == ["Name", "", "Name 1", "1", "Name 2", "2", "Name 3", "3"]
    view = drawn(build_design_area(state, None), TableView)
    assert not view.keys.can_request_focus
    kinds = [{"title": "Paid", "format": "number"}, {"title": "Due", "format": "date"}]
    ops.set_prop(state.doc, table.id, "columns", kinds)
    ops.set_prop(state.doc, table.id, "page_size", 2)
    view = drawn(build_design_area(state, None), TableView)
    assert view.rows[0] == (1234.5, date(2026, 12, 1)) and len(view.shown) == 2
    assert all(button.disabled for button in view.footer.controls[1:])
    ops.set_prop(state.doc, table.id, "page_size", 0)
    ops.set_prop(state.doc, table.id, "columns", [{"title": "Name"}])
    [row] = fill(state, "Row")
    row.children = [table]
    assert shown() == ["table1: set its width, or turn on expand"]


def test_a_chart_in_the_canvas(state):
    [chart] = fill(state, "Chart")
    view = drawn(build_design_area(state, None), ChartView)
    assert [len(group.rods) for group in view.plot.content.groups] == [1] * 4
    ops.set_prop(state.doc, chart.id, "series", ["Income", "Expenses", "Taxes", "Others"])
    view = drawn(build_design_area(state, None), ChartView)
    assert [len(group.rods) for group in view.plot.content.groups] == [4] * 4
    [row] = fill(state, "Row")
    row.children = [chart]
    assert "chart1: set its width, or turn on expand" in texts(
        form_of(build_design_area(state, None))
    )


@pytest.fixture
def ask(state):
    state.new_form("ask", "Dialog")
    return state


def test_a_dialog_in_the_canvas(ask):
    form = ask.doc.form
    column, row = form.children
    field = ops.add_component(ask.doc, "TextField", form.id, 0)
    ops.set_prop(ask.doc, field.id, "expand", True)
    canvas = Canvas(ask)
    box = canvas.stack("ask").controls[0]
    assert (box.width, box.height, box.border_radius) == (400, None, 28)
    assert box.bgcolor == ft.Colors.SURFACE_CONTAINER_HIGH
    assert texts(box)[0] == "Ask"
    assert not frames(canvas.area, {})[field.id].expand  # it has the height of its content
    ops.set_prop(ask.doc, form.id, "height", 300)
    ops.set_prop(ask.doc, form.id, "bgcolor", "error")
    ops.set_prop(ask.doc, form.id, "border_radius", 0)
    canvas = Canvas(ask)
    assert frames(canvas.area, {})[field.id].expand
    assert canvas.stack("ask").controls[0].bgcolor == ft.Colors.ERROR
    assert canvas.stack("ask").controls[0].border_radius == 0


def test_drop_in_the_free_space_of_a_dialog(ask):
    canvas = Canvas(ask, column1=(352, 40), row1=(352, 32))
    title = drawn(form_of(canvas.area), ft.Text)
    title.on_size_change(SimpleNamespace(width=50, height=32))
    # padding 24, title 32, space 16: the column is from 72 to 112, and the row from 122 to 154
    canvas.move("Label", "ask", 30, 115)
    assert canvas.mark("row1") == "top"
    canvas.move("Label", "ask", 30, 160)
    assert canvas.mark("row1") == "bottom"


def test_the_mouse_under_zoom(state):
    fill(state, "Label", "Button")
    canvas = Canvas(state, label1=(50, 20), button1=(60, 40))
    canvas.view.scale = 2
    canvas.frame("button1").on_hover(SimpleNamespace(local_position=ft.Offset(0, 30)))
    canvas.move("button1", "label1", y=-10)  # the mouse is 15 below that corner
    assert canvas.mark("label1") == "top"
    canvas.move("button1", "label1", y=0)
    assert canvas.mark("label1") == "bottom"


def test_drop_in_a_stack_under_zoom(state):
    """A component dropped where its corner is, not where the corner of its picture is."""
    [stack] = fill(state, "Stack")
    label = ops.add_component(state.doc, "Label", stack.id, 0, (0, 0))
    canvas = Canvas(state)
    canvas.view.scale = 2
    canvas.frame("label1").on_hover(SimpleNamespace(local_position=ft.Offset(20, 10)))
    canvas.drop("label1", "stack1", x=90, y=55)  # the mouse is at 100, 60
    assert label.props == {"left": 80, "top": 50}


def grips(canvas, name):
    """The handles of a component on screen, by the sizes they change."""
    found = {}
    for control in canvas.stack(name).controls:
        if isinstance(control.data, tuple) and control.visible:
            found[control.data] = control.content
    return found


W, H = ("width",), ("height",)
ALL = {W, H, W + H}


@pytest.mark.parametrize(
    ("parent", "around", "props", "shown"),
    [
        ("Column", {}, {}, ALL),
        ("Column", {"expand": True}, {"expand": True}, {W}),
        ("Column", {}, {"expand": True}, ALL),  # no height to fill: it is not obeyed
        ("Column", {"horizontal_alignment": "stretch"}, {}, {H}),
        ("Row", {}, {"expand": True}, {H}),
        ("Row", {"vertical_alignment": "stretch"}, {}, {W}),
        ("Grid", {}, {}, {H}),
        ("Stack", {}, {"left": 1, "right": 1}, {H}),
        ("Stack", {}, {"left": 1, "top": 1, "bottom": 1}, {W}),
    ],
)
def test_handles_only_where_the_layout_obeys(state, parent, around, props, shown):
    state.doc.form.children[0].props["expand"] = True
    [box] = fill(state, parent)
    box.props.update(around)
    [button] = fill(state, "Button", parent=box)
    button.props.update(props)
    state.select(button.id)
    canvas = Canvas(state, button1=(100, 40))
    assert set(grips(canvas, "button1")) == shown


def test_handles_need_one_component_with_room(state):
    label, button = fill(state, "Label", "Button")
    canvas = Canvas(state, label1=(50, 20), button1=(100, 40))
    assert grips(canvas, "button1") == {}
    state.select(button.id)
    assert set(grips(canvas, "button1")) == ALL
    canvas.view.scale = 0.25  # 25 x 10 on the screen
    canvas.view.on_zoom()
    outline = canvas.stack("button1").controls[1]
    assert outline.border.top.width == 8  # 2 on the screen
    assert set(grips(canvas, "button1")) == {W}
    assert (
        grips(canvas, "button1")[W].content.content.width == 32
    )  # 8 on the screen, and all of it works
    canvas.view.scale = 1
    state.toggle(label.id)
    assert grips(canvas, "button1") == {}


def pull(canvas, name, sizes, x, y):
    """`x` and `y`: how far, on the screen. The mouse is held at 3, 3 of the handle."""
    grip, target = grips(canvas, name)[sizes], drawn(canvas.area, ft.DragTarget)
    place = {"local_position": ft.Offset(3, 3), "global_position": ft.Offset(103, 203)}
    grip.content.on_hover(SimpleNamespace(**place))
    event = SimpleNamespace(src=grip, global_position=ft.Offset(100 + x, 200 + y))
    canvas.frame("column1").content.on_move(event)
    target.on_move(event)
    assert "button1" not in texts(canvas.area)  # its size instead
    target.on_leave(event)
    if name == "button1":
        assert name in texts(canvas.area)
    target.on_move(event)
    target.on_accept(event)


def test_pull_a_handle(state):
    [button] = fill(state, "Button")
    button.props["margin"] = 5
    state.select(button.id)
    canvas = Canvas(state, button1=(110, 50))
    canvas.view.scale = 2
    pull(canvas, "button1", W + H, 40, 20)
    assert (button.props["width"], button.props["height"]) == (120, 50)
    state.undo()
    button = state.doc.form.children[0].children[0]
    assert "width" not in button.props and "height" not in button.props
    button.props.update(min_width=80, max_width=130)
    for x, width in ((-900, 80), (900, 130)):
        state.select(button.id)
        canvas.names["button1"] = button
        canvas.stack("button1").on_size_change(SimpleNamespace(width=110, height=50))
        pull(canvas, "button1", W, x, 700)
        assert button.props["width"] == width and "height" not in button.props


def test_pull_the_form(state):
    form = state.doc.form
    state.select(form.id)
    canvas = Canvas(state)
    client = drawn(canvas.area, ft.Card).content  # the size inside the window
    assert (client.width, client.height) == (800 - 14, 600 - 38)
    canvas.stack(form.name).on_size_change(SimpleNamespace(width=786, height=562))
    pull(canvas, form.name, W + H, 10, -20)
    assert (form.props["width"], form.props["height"]) == (810, 580)


def test_the_name_of_what_is_selected(state):
    [button] = fill(state, "Button")
    canvas = Canvas(state)
    assert "button1" not in texts(canvas.area)
    state.select(button.id)
    assert "button1" in texts(canvas.area)


def test_a_date_picker_in_the_canvas(state):
    field = draw(state, "DatePicker", ft.TextField, value="2026-12-31", label="Due")
    assert "2026" in field.value and field.label == "Due"
    assert not field.can_request_focus and isinstance(field.suffix_icon, ft.Icon)


def test_bars_in_the_canvas(state):
    column = state.doc.form.children[0]
    area = build_design_area(state, None)

    def pages():
        """The boxes of the form around its column, from the outside."""
        around = ancestors(area, frames(area, {})[column.id])
        return [c for c in around if isinstance(c, ft.Container) and c.padding in (0, 10)]

    state.select(None)
    assert [page.padding for page in pages()] == [10]
    for kind in ("ContextMenu", "MenuBar", "ToolBar"):
        state.select(None)
        state.add(kind)
    bar, _, tools = state.doc.form.children[:3]
    [menu] = bar.children
    state.apply(ops.set_prop, menu.id, "text", "File")
    state.apply(ops.set_prop, bar.id, "bgcolor", "#112233")
    page, body = pages()
    found = frames(area, {})
    assert (page.padding, body.padding) == (0, 10)
    assert page.content.controls == [found[bar.id], found[tools.id], body]
    assert body.content.controls == [found[column.id]]
    drawn = {key for key in found if not key.startswith("size:")}
    assert drawn == {bar.id, menu.id, tools.id, column.id}  # the items are in the tree
    assert "File" in texts(page) and "Item 1" not in texts(page)
    assert "#112233" in [getattr(c, "bgcolor", None) for c in ancestors(area, found[menu.id])]
    state.apply(ops.remove_components, [bar.id, tools.id])
    assert [page.padding for page in pages()] == [10]


def test_the_status_bar_in_the_canvas(state):
    column = state.doc.form.children[0]
    area = build_design_area(state, None)
    state.add("StatusBar")
    [bar] = [n for n in state.doc.form.children if n.type == "StatusBar"]
    assert state.selected == [bar.id]
    found = frames(area, {})
    around = ancestors(area, found[bar.id])
    root = next(c for c in around if isinstance(c, ft.Column) and found[bar.id] in c.controls)
    assert root.controls[-1] is found[bar.id] and root.controls[0].padding == 10
    assert found[column.id] not in root.controls and "Ready" in texts(root)
    state.apply(ops.remove_components, [bar.id])
    assert "Ready" not in texts(area)


def test_a_button_of_a_tool_bar_in_the_canvas(state):
    state.add("ToolBar")
    state.add("Button")
    button = drawn(build_design_area(state, None), ft.Button)
    assert button.style.elevation == {ft.ControlState.DISABLED: 0}
    assert button.style.bgcolor == {ft.ControlState.DISABLED: ft.Colors.TRANSPARENT}
