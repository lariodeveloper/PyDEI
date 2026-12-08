import uuid

import pytest

from pydei.core import Node
from pydei.runtime.components import COMPONENT_CLASSES, Component, Label
from pydei.runtime.renderer import build_control


def make_label():
    node = Node(id=str(uuid.uuid4()), type="Label", name="label1", props={"value": "a"})
    return Label(node, build_control(node, []))


def test_read_and_write_prop_updates_control():
    label = make_label()
    assert label.value == "a" and label.size == 14
    label.value = "b"  # control is not on a page: request_update does nothing
    assert label.control.value == "b" and label.value == "b"
    assert label.name == "label1" and label.type == "Label"


def test_invalid_value_and_unknown_attr():
    label = make_label()
    with pytest.raises(TypeError):
        label.size = "big"
    with pytest.raises(AttributeError):
        label.colour = "red"
    with pytest.raises(AttributeError):
        label.colour  # noqa: B018


def test_invalid_choice_is_value_error():
    node = Node(id=str(uuid.uuid4()), type="Row", name="row1")
    row = COMPONENT_CLASSES["Row"](node, build_control(node, []))
    with pytest.raises(ValueError):
        row.alignment = "middle"


def test_unknown_type_component():
    node = Node(id=str(uuid.uuid4()), type="Slider", name="s1")
    comp = Component(node, build_control(node, []))
    with pytest.raises(AttributeError):
        comp.value = 1


def test_classes():
    assert set(COMPONENT_CLASSES) == {"Column", "Row", "Label", "Button", "TextField"}


def test_textfield_value_reflects_typed_text():
    node = Node(id=str(uuid.uuid4()), type="TextField", name="tf1")
    tf = COMPONENT_CLASSES["TextField"](node, build_control(node, []))
    tf.control.value = "typed by the user"  # Flet updates the control as the user types
    assert tf.value == "typed by the user"
    tf.control.value = None
    assert tf.value == ""
