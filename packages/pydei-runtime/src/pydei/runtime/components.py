"""PyDEI components: typed wrappers over Flet controls used by the user's code."""

from collections.abc import Sequence
from typing import NoReturn

import flet as ft

from pydei.core import ComponentSpec, Node, check_props, check_value, get_spec

from .renderer import apply_prop
from .updates import request_update

_OWN = frozenset({"name", "type", "control"})
# Properties the user changes on screen: read back from the Flet control.
_EDITED_BY_USER = ("TextField", "TextArea", "CheckBox", "Select")  # its value


class _Sides(dict):
    """The sides of a spacing. Read-only: changing one of them would not update the screen."""

    def _read_only(self, *args: object, **kwargs: object) -> NoReturn:
        raise TypeError("Assign the whole property, as in: label.margin = {'left': 8}")

    __setitem__ = __delitem__ = update = pop = popitem = clear = setdefault = __ior__ = _read_only


def _frozen(value: object) -> object:
    if isinstance(value, dict):
        return _Sides(value)
    return tuple(value) if isinstance(value, list) else value


class Component:
    """Assigning a property updates the screen. The Flet control is in `.control`."""

    name: str
    type: str
    control: ft.Control
    _box: ft.Control
    _spec: ComponentSpec | None
    _values: dict[str, object]

    def __init__(self, node: Node, control: ft.Control, box: ft.Control) -> None:
        spec = get_spec(node.type)
        props = spec.props if spec else ()
        values = {p.name: _frozen(node.props.get(p.name, p.default)) for p in props}
        object.__setattr__(self, "_spec", spec)
        object.__setattr__(self, "_values", values)
        object.__setattr__(self, "name", node.name)
        object.__setattr__(self, "type", node.type)
        object.__setattr__(self, "control", control)
        object.__setattr__(self, "_box", box)

    def __getattr__(self, name: str) -> object:
        values = object.__getattribute__(self, "_values")
        if name == "value" and self.type in _EDITED_BY_USER:
            value = self.control.value
            return self._spec.prop("value").default if value is None else value
        if name in values:
            return values[name]
        raise AttributeError(f"{type(self).__name__} has no attribute {name!r}")

    def __dir__(self) -> list[str]:
        """The name and the properties: what a debugger shows inside the component."""
        return ["name", *self._values]

    def __repr__(self) -> str:
        """The name and the properties that aren't the default ones."""
        shown = {"name": self.name}
        for prop in self._spec.props if self._spec else ():
            value = getattr(self, prop.name)
            if value != prop.default:
                shown[prop.name] = value
        if shown.get("password") and "value" in shown:
            shown["value"] = "***"  # a repr ends up in logs
        return f"{self.type}({', '.join(f'{k}={v!r}' for k, v in shown.items())})"

    def __setattr__(self, name: str, value: object) -> None:
        if name in _OWN:
            object.__setattr__(self, name, value)
            return
        prop = self._spec.prop(name) if self._spec else None
        if prop is None:
            raise AttributeError(f"{self.type} has no property {name!r}")
        if message := check_value(prop, value):
            wrong_type = message.startswith("expected")
            raise (TypeError if wrong_type else ValueError)(f"{self.name}.{name}: {message}")
        if name == "value" and (message := check_props(self.type, self._values | {name: value})):
            raise ValueError(f"{self.name}.{name}: {message}")
        self._values[name] = _frozen(value)
        apply_prop(self.control, self._box, self.type, name, self._values)
        request_update(self._box)


class _Visual(Component):
    """What every component has."""

    tooltip: str
    expand: bool
    width: int | None
    height: int | None
    min_width: int | None
    min_height: int | None
    max_width: int | None
    max_height: int | None
    margin: int | dict[str, int]
    padding: int | dict[str, int] | None
    bgcolor: str | None
    border_radius: int | None
    visible: bool


class _WithText(_Visual):
    color: str | None
    font_family: str
    size: int | None
    bold: bool
    italic: bool
    semantics_label: str


class Column(_Visual):
    spacing: int
    alignment: str
    horizontal_alignment: str
    disabled: bool
    scroll: bool


class Row(_Visual):
    spacing: int
    alignment: str
    vertical_alignment: str
    wrap: bool
    disabled: bool


class Label(_WithText):
    value: str
    size: int
    text_align: str
    max_lines: int | None


class Button(_WithText):
    text: str
    disabled: bool
    autofocus: bool


class TextField(_WithText):
    value: str
    label: str
    hint: str
    text_align: str
    password: bool
    read_only: bool
    max_length: int | None
    disabled: bool
    autofocus: bool


class TextArea(_WithText):
    value: str
    label: str
    hint: str
    text_align: str
    lines: int
    read_only: bool
    max_length: int | None
    disabled: bool
    autofocus: bool


class CheckBox(_WithText):
    value: bool
    label: str
    disabled: bool
    autofocus: bool


class Select(_WithText):
    options: Sequence[str]
    value: str | None
    label: str
    hint: str
    disabled: bool
    autofocus: bool


class Image(_Visual):
    src: str
    fit: str
    semantics_label: str


COMPONENT_CLASSES: dict[str, type[Component]] = {
    c.__name__: c
    for c in (Column, Row, Label, Button, TextField, TextArea, CheckBox, Select, Image)
}
