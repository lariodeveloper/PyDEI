import uuid

import flet as ft
import pytest

from pydei.core import Node
from pydei.runtime.renderer import apply_prop, build_control


def n(type_, **props):
    return Node(id=str(uuid.uuid4()), type=type_, name="x1", props=props)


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
    apply_prop(col, "Column", "scroll", False)
    assert col.scroll is None


def test_children_and_form():
    child = ft.Text("a")
    form = build_control(n("Form", title="T"), [child])
    assert isinstance(form, ft.Column) and form.controls == [child] and form.expand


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
    button = build_control(n("Button"), [])
    assert button.expand is None
    apply_prop(button, "Button", "expand", True)
    assert button.expand is True
    apply_prop(button, "Button", "expand", False)
    assert button.expand is None
