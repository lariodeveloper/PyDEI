import uuid

import flet as ft
import pytest

from pydei.core import REGISTRY, Node
from pydei.runtime import renderer
from pydei.runtime.renderer import apply_prop


def n(type_, **props):
    return Node(id=str(uuid.uuid4()), type=type_, name="x1", props=props)


def build_control(node, children):
    return renderer.build_control(node, children)[0]


def box(node, children=()):
    return renderer.build_control(node, list(children))[1]


def test_label():
    c = build_control(n("Label", value="Hi", bold=True), [])
    assert isinstance(c, ft.Text) and c.value == "Hi" and c.weight == ft.FontWeight.BOLD


def test_defaults_are_applied():
    c = build_control(n("Column"), [])
    assert c.spacing == 10 and c.alignment == ft.MainAxisAlignment.START


@pytest.mark.parametrize(
    "value,expected",
    [
        ("space_between", ft.MainAxisAlignment.SPACE_BETWEEN),
        ("center", ft.MainAxisAlignment.CENTER),
    ],
)
def test_alignment_mapping(value, expected):
    assert build_control(n("Row", alignment=value), []).alignment == expected


def test_cross_axis_and_scroll():
    col = build_control(n("Column", horizontal_alignment="stretch", scroll=True), [])
    assert col.horizontal_alignment == ft.CrossAxisAlignment.STRETCH
    assert col.scroll == ft.ScrollMode.AUTO
    row = build_control(n("Row", wrap=True), [])
    assert row.vertical_alignment == ft.CrossAxisAlignment.CENTER and row.wrap
    apply_prop(col, None, "Column", "scroll", {"scroll": False})
    assert col.scroll is None


def test_children_and_form():
    child = ft.Text("a")
    form = build_control(n("Form", title="T"), [child])
    assert isinstance(form, ft.Column) and form.controls == [child] and form.expand


@pytest.mark.parametrize("tools", [False, True])
@pytest.mark.parametrize("status", [False, True])
def test_the_bars_are_around_the_components(tools, status):
    middle = [n("Label"), n("ContextMenu")]
    node = n("Form")
    node.children = [n("ToolBar")] * tools + middle + [n("StatusBar")] * status
    top, label, bottom = ft.Row(), ft.Text(), ft.Row()
    column, root = renderer.build_control(node, [top] * tools + [label] + [bottom] * status)
    assert column.controls == [label]
    if not (tools or status):
        assert root is column and renderer.page_padding(root, 10) == 10
        return
    body = root.controls[int(tools)]
    assert root.controls == [top] * tools + [body] + [bottom] * status
    assert (body.padding.top, body.padding.bottom) == (10 * tools, 10 * status)
    assert renderer.page_padding(root, 24) == 0 and body.padding == 24


def test_status_bar():
    assert box(n("StatusBar")).bgcolor == ft.Colors.SURFACE_CONTAINER
    assert box(n("StatusBar")).padding == ft.Padding.all(6)
    line = renderer.build_control(n("Separator"), [], False, "StatusBar")[0]
    assert line.width == 1


def test_progress_bar():
    bar, around = renderer.build_control(n("ProgressBar", value=30, padding=4, bgcolor="red"), [])
    assert (bar.value, bar.border_radius, bar.bgcolor) == (0.3, 3, "red")
    assert around.padding == ft.Padding.all(4) and around.bgcolor is None
    assert build_control(n("ProgressBar", value=30, max=20), []).value == 1
    assert build_control(n("ProgressBar", value=30, indeterminate=True), []).value is None


def test_radio_group():
    props = {"options": ["SP", "RJ"], "value": "RJ", "label": "State", "autofocus": True}
    field = build_control(n("RadioGroup", **props, bold=True, size=20), [])
    title, line = field.content.controls
    assert (title.value, title.visible, title.style.weight) == ("State", True, ft.FontWeight.BOLD)
    assert isinstance(line, ft.Column) and [r.label for r in line.controls] == ["SP", "RJ"]
    assert [r.autofocus for r in line.controls] == [False, True]  # the one chosen
    assert line.controls[0].label_style.size == 20
    field = build_control(n("RadioGroup", options=["SP"], horizontal=True, value="MG"), [])
    title, line = field.content.controls
    assert isinstance(line, ft.Row) and line.wrap and not title.visible
    assert [part.tight for part in line.controls] == [True]
    assert field.value is None  # it is not one of them


def test_a_disabled_radio_group_is_faded():
    field = build_control(n("RadioGroup", options=["SP"], color="red", disabled=True), [])
    title, line = field.content.controls
    assert title.opacity == 0.38
    assert line.controls[0].label_style.color == ft.Colors.with_opacity(0.38, "red")


def test_radio_group_label_for_screen_readers():
    assert box(n("RadioGroup", label="State")).content.label == "State"
    assert box(n("RadioGroup", label="State", semantics_label="UF")).content.label == "UF"


def test_button_and_textfield():
    assert build_control(n("Button", text="Go"), []).content == "Go"
    tf = build_control(n("TextField", hint="name", password=True), [])
    assert tf.hint_text == "name" and tf.password


def test_unknown_type_placeholder():
    c = build_control(n("Slider"), [])
    assert isinstance(c, ft.Container) and "<Slider>" in c.content.value


def test_unknown_prop_is_ignored():
    assert build_control(n("Label", colour="red"), []).value == "Label"


def test_expand_false_is_left_unset():
    # Flet 1.1.4 wraps any control whose expand is not None in Expanded, which breaks a
    # wrapping Row (the child of a Flutter Wrap): the screen shows a grey error box.
    button, outer = renderer.build_control(n("Button"), [])
    assert outer.expand is None
    apply_prop(button, outer, "Button", "expand", {"expand": True})
    assert outer.expand is True and button.expand is None
    apply_prop(button, outer, "Button", "expand", {"expand": False})
    assert outer.expand is None


@pytest.mark.parametrize(
    "kind",
    [kind for kind, spec in REGISTRY.items() if spec.prop("max_width")],
)
def test_the_box_has_the_size_and_the_place(kind):
    props = {"width": 50, "min_height": 9, "margin": {"left": 3}, "visible": False}
    c = box(n(kind, tooltip="Tip", **props))
    assert isinstance(c, ft.Container)
    assert (c.width, c.min_height, c.max_width) == (50, 9, None)
    assert c.margin == ft.Margin(3, 0, 0, 0)
    assert c.visible is False and c.tooltip == "Tip"
    assert box(n(kind)).tooltip is None


@pytest.mark.parametrize("kind", ["Column", "Row", "Label"])
def test_the_box_draws_what_the_control_cannot(kind):
    c = box(n(kind, bgcolor="#253142", padding=4, border_radius=6))
    assert (c.bgcolor, c.border_radius, c.padding) == ("#253142", 6, ft.Padding.all(4))


def test_a_box_without_round_corners_cuts_nothing():
    assert box(n("Row")).border_radius is None  # with 0, Flet cuts the label of a field inside


def test_theme_color():
    assert build_control(n("Label", color="on_surface"), []).color == ft.Colors.ON_SURFACE


def test_label_text():
    props = {"font_family": "Consolas", "italic": True, "text_align": "end", "max_lines": 2}
    c = build_control(n("Label", semantics_label="Total", **props), [])
    assert (c.font_family, c.italic, c.text_align) == ("Consolas", True, ft.TextAlign.END)
    assert (c.max_lines, c.overflow) == (2, ft.TextOverflow.ELLIPSIS)
    assert c.semantics_label == "Total"
    c = build_control(n("Label"), [])
    assert (c.font_family, c.max_lines, c.overflow, c.semantics_label) == (None,) * 4


def test_button_style():
    assert build_control(n("Button"), []).style is None  # Material's
    c = build_control(n("Button", bgcolor="primary", padding=30, border_radius=2), [])
    assert c.bgcolor == ft.Colors.PRIMARY and c.style.padding == ft.Padding.all(30)
    assert c.style.shape.radius == 2 and c.style.text_style is None
    text = build_control(n("Button", italic=True), []).style.text_style
    assert text.italic and text.size == 14 and text.weight == ft.FontWeight.W_500
    text = build_control(n("Button", bold=True, size=20), []).style.text_style
    assert text.size == 20 and text.weight == ft.FontWeight.BOLD


def test_button_label_for_screen_readers():
    c = build_control(n("Button", text="X", semantics_label="Close"), [])
    assert (c.content.value, c.content.semantics_label) == ("X", "Close")


def test_textfield_style():
    c = build_control(n("TextField"), [])
    assert (c.text_style, c.border, c.content_padding, c.text_size) == (None,) * 4
    props = {"bold": True, "size": 20, "border_radius": 9, "padding": {"top": 1}}
    c = build_control(n("TextField", max_length=5, read_only=True, autofocus=True, **props), [])
    assert c.text_size == 20 and c.text_style.weight == ft.FontWeight.BOLD
    assert c.border.border_radius == 9 and c.content_padding == ft.Padding(0, 1, 0, 0)
    assert c.max_length == 5 and c.read_only and c.autofocus


def test_textfield_label_for_screen_readers():
    merged = box(n("TextField", semantics_label="Customer")).content
    assert isinstance(merged, ft.MergeSemantics)  # Semantics alone does not reach the reader
    assert merged.content.label == "Customer"
    assert isinstance(merged.content.content, ft.TextField)


def test_text_area():
    area = build_control(n("TextArea", value="a\nb", hint="h", lines=4), [])
    assert area.multiline and area.min_lines == 4 and area.max_lines is None
    assert (area.value, area.hint_text, area.fit_parent_size) == ("a\nb", "h", False)
    assert build_control(n("TextArea", height=200), []).fit_parent_size
    assert area.text_vertical_align == ft.VerticalAlignment.START and area.align_label_with_hint
    control, _ = renderer.build_control(n("TextArea"), [], fill_height=True)
    assert control.fit_parent_size
    control, _ = renderer.build_control(n("TextField"), [], fill_height=True)
    assert not control.fit_parent_size


def test_check_box():
    check = build_control(n("CheckBox", value=True, label="News", bold=True, color="error"), [])
    assert check.value is True and check.label.value == "News"
    assert check.label.weight == ft.FontWeight.BOLD and check.label.color == ft.Colors.ERROR
    check = build_control(n("CheckBox", semantics_label="Get news"), [])
    assert check.label.value == "CheckBox" and check.label.semantics_label == "Get news"
    check = build_control(n("CheckBox", label="", semantics_label="Get news"), [])
    assert check.label is None and check.semantics_label == "Get news"


def test_select():
    select = build_control(n("Select", options=["SP", "RJ"], value="RJ", hint="h", size=20), [])
    assert [o.key for o in select.options] == ["SP", "RJ"]
    assert (select.value, select.hint_text, select.text_size) == ("RJ", "h", 20)
    assert build_control(n("Select"), []).text_size == 16  # as in a TextField
    assert build_control(n("Select", options=["SP"], value="RJ"), []).value is None
    assert box(n("Select")).content.content.content.width == 300  # and so has a TextField


def test_image():
    image = build_control(n("Image", src="logo.png", fit="cover", border_radius=8), [])
    assert (image.src, image.fit, image.border_radius) == ("logo.png", ft.BoxFit.COVER, 8)
    assert image.visible and image.exclude_from_semantics
    image = build_control(n("Image", semantics_label="Our logo"), [])
    assert image.semantics_label == "Our logo" and not image.exclude_from_semantics
    assert not image.visible  # Flet shows an error for an empty address


@pytest.mark.parametrize("kind", ["TextArea", "Select"])
def test_fields_are_alike(kind):
    node = n(kind, padding=5, border_radius=9, italic=True, semantics_label="Notes")
    control, around = renderer.build_control(node, [])
    assert control.content_padding.left == 5 and control.border.border_radius == 9
    assert control.text_style.italic and around.content.content.label == "Notes"


def test_row_scroll():
    assert build_control(n("Row", scroll=True), []).scroll == ft.ScrollMode.AUTO
    row, outer = renderer.build_control(n("Row", scroll=True, wrap=True), [])
    assert row.scroll is None  # a row that scrolls has no width to wrap at
    apply_prop(row, outer, "Row", "wrap", {"scroll": True, "wrap": False})
    assert row.scroll == ft.ScrollMode.AUTO and not row.wrap


def test_grid():
    child = ft.Text("a")
    grid = build_control(n("Grid", columns=3, run_spacing=4), [child])
    assert isinstance(grid, ft.ResponsiveRow) and grid.controls == [child]
    assert (grid.columns, grid.spacing, grid.run_spacing) == (3, 10, 4)


def in_container(parent, **props):
    return renderer.build_control(n("Label", **props), [], parent_type=parent)[1]


def test_what_a_container_gives_to_a_child():
    assert in_container("Grid").col == 1 and in_container("Grid", column_span=2).col == 2
    c = in_container("Stack", left=0, bottom=5)
    assert (c.left, c.top, c.right, c.bottom) == (0, None, None, 5)
    assert in_container("Column", left=3).left is None  # Flet shows an error there


def test_stack():
    control, outer = renderer.build_control(n("Stack"), [ft.Text("a")])
    assert isinstance(control, ft.Stack) and (outer.width, outer.height) == (300, 200)


def tab_view(labels, fill_height=False, **props):
    pages = [box(n("Tab", label=label)) for label in labels]
    return *renderer.build_control(n("TabView", **props), pages, fill_height), pages


def test_tab_view():
    tabs, outer, pages = tab_view(["One", "Two"], selected_index=1)
    bar = tabs.content.controls[0]
    assert [t.label for t in bar.tabs] == ["One", "Two"] and tabs.length == 2
    assert tabs.selected_index == 1 and [p.visible for p in pages] == [False, True]
    assert tabs.content.controls[1:] == pages
    assert isinstance(pages[0].content, ft.Column) and pages[0].padding == ft.Padding.all(10)
    apply_prop(pages[0].content, pages[0], "Tab", "label", {"label": "First"})
    assert bar.tabs[0].label == "First"


def test_tab_view_selection_out_of_range():
    tabs, _, pages = tab_view(["One", "Two"], selected_index=9)
    assert tabs.selected_index == 1 and pages[1].visible
    tabs, _, _ = tab_view([])
    assert (tabs.length, len(tabs.content.controls[0].tabs)) == (1, 1)  # Flutter needs one


def test_tab_view_height():
    tabs, outer, pages = tab_view(["One"])
    assert tabs.content.tight and not pages[0].expand
    apply_prop(tabs, outer, "TabView", "height", {"height": 90})
    assert not tabs.content.tight and pages[0].expand and outer.height == 90
    for given in ({"fill_height": True}, {"height": 90}):
        tabs, _, pages = tab_view(["One"], **given)
        assert not tabs.content.tight and pages[0].expand


def test_the_menu_of_a_select_is_not_a_focus_change():
    select = build_control(Node(id="1", type="Select", name="s"), [])
    assert select.on_focus(None)
    select.on_click(None)
    assert not select.on_blur(None)  # the menu opened
    assert not select.on_focus(None)  # and closed
    assert select.on_blur(None)


def test_a_disabled_check_box_has_a_faded_label():
    check = build_control(n("CheckBox", label="News", disabled=True, color="error"), [])
    assert check.disabled and check.label.color == ft.Colors.with_opacity(0.38, ft.Colors.ERROR)
    box = build_control(n("CheckBox", label="News"), [])
    values = {p.name: p.default for p in REGISTRY["CheckBox"].props} | {"label": "News"}
    assert box.label.color is None
    apply_prop(box, box, "CheckBox", "disabled", values | {"disabled": True})
    assert box.disabled and box.label.color == ft.Colors.with_opacity(0.38, ft.Colors.ON_SURFACE)


@pytest.mark.parametrize("kind", ["TextField", "TextArea", "Select", "DatePicker", "NumberField"])
def test_an_empty_label_does_not_hide_the_hint(kind):
    c = build_control(n(kind, hint="Hint"), [])
    assert c.label is None and c.hint_text == "Hint"
    assert build_control(n(kind, label="Title"), []).label == "Title"
