import uuid

import pytest

from pydei.core import Node
from pydei.runtime.components import COMPONENT_CLASSES, Component, Label
from pydei.runtime.renderer import build_control


def make_label():
    node = Node(id=str(uuid.uuid4()), type="Label", name="label1", props={"value": "a"})
    return Label(node, *build_control(node, []))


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


def test_properties_of_the_box():
    label = make_label()
    box = label._box
    label.bgcolor = "primary"
    label.margin = {"left": 8}
    label.width = 90
    assert (box.bgcolor, box.margin.left, box.width) == ("primary", 8, 90)
    label.bgcolor = label.width = None
    assert (box.bgcolor, box.width) == (None, None)


def test_a_part_of_a_style_keeps_the_others():
    node = Node(id=str(uuid.uuid4()), type="Button", name="b1", props={"padding": 30})
    button = COMPONENT_CLASSES["Button"](node, *build_control(node, []))
    button.border_radius = 3
    assert button.control.style.padding.left == 30 and button.control.style.shape.radius == 3
    button.padding = button.border_radius = None
    assert button.control.style is None


def test_changing_a_dict_in_place_is_an_error():
    label = make_label()
    label.margin = sides = {"left": 8}
    sides["left"] = 9
    assert label.margin == {"left": 8}
    with pytest.raises(TypeError):
        label.margin["left"] = 9  # the screen would not change
    assert repr(label) == "Label(name='label1', value='a', margin={'left': 8})"


def test_wrong_values_say_why():
    label = make_label()
    with pytest.raises(ValueError, match="label1.color: 'red' is not a color"):
        label.color = "red"
    with pytest.raises(ValueError):
        label.width = -1
    with pytest.raises(TypeError):
        label.margin = "8"


def test_every_property_is_typed():
    """The editor completes `self.label1.` from these annotations."""
    from pydei.core import REGISTRY

    for name, cls in COMPONENT_CLASSES.items():
        typed = {k for c in cls.__mro__ for k in getattr(c, "__annotations__", {})}
        assert {p.name for p in REGISTRY[name].props} <= typed


def test_invalid_choice_is_value_error():
    node = Node(id=str(uuid.uuid4()), type="Row", name="row1")
    row = COMPONENT_CLASSES["Row"](node, *build_control(node, []))
    with pytest.raises(ValueError):
        row.alignment = "middle"


def test_unknown_type_component():
    node = Node(id=str(uuid.uuid4()), type="Slider", name="s1")
    comp = Component(node, *build_control(node, []))
    with pytest.raises(AttributeError):
        comp.value = 1


def test_classes():
    assert set(COMPONENT_CLASSES) == {"Column", "Row", "Label", "Button", "TextField"}


def test_textfield_value_reflects_typed_text():
    node = Node(id=str(uuid.uuid4()), type="TextField", name="tf1")
    tf = COMPONENT_CLASSES["TextField"](node, *build_control(node, []))
    tf.control.value = "typed by the user"  # Flet updates the control as the user types
    assert tf.value == "typed by the user"
    tf.control.value = None
    assert tf.value == ""


def test_repr_and_dir_are_for_the_user():
    label = make_label()
    assert repr(label) == "Label(name='label1', value='a')"  # not the defaults
    label.size = 20
    assert repr(label) == "Label(name='label1', value='a', size=20)"
    assert {"bold", "name", "size", "value"} <= set(dir(label))  # what a debugger shows


def test_repr_shows_typed_text_but_not_a_password():
    node = Node(id=str(uuid.uuid4()), type="TextField", name="field", props={})
    field = COMPONENT_CLASSES["TextField"](node, *build_control(node, []))
    field.control.value = "typed"
    assert repr(field) == "TextField(name='field', value='typed')"
    field.password = True
    assert repr(field) == "TextField(name='field', value='***', password=True)"


def test_repr_of_an_unknown_type():
    node = Node(id=str(uuid.uuid4()), type="Chart", name="chart1", props={})
    assert repr(Component(node, None, None)) == "Chart(name='chart1')"
