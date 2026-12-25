"""PyDEI components: typed wrappers over Flet controls used by the user's code."""

import flet as ft

from pydei.core import ComponentSpec, Node, check_value, get_spec

from .renderer import apply_prop
from .updates import request_update

_OWN = frozenset({"name", "type", "control"})
# Properties the user changes on screen: read back from the Flet control.
_EDITED_BY_USER = frozenset({("TextField", "value")})


class Component:
    """Assigning a property updates the screen. The Flet control is in `.control`."""

    name: str
    type: str
    control: ft.Control
    _spec: ComponentSpec | None
    _values: dict[str, object]

    def __init__(self, node: Node, control: ft.Control) -> None:
        spec = get_spec(node.type)
        values = {p.name: node.props.get(p.name, p.default) for p in spec.props} if spec else {}
        object.__setattr__(self, "_spec", spec)
        object.__setattr__(self, "_values", values)
        object.__setattr__(self, "name", node.name)
        object.__setattr__(self, "type", node.type)
        object.__setattr__(self, "control", control)

    def __getattr__(self, name: str) -> object:
        values = object.__getattribute__(self, "_values")
        if (self.type, name) in _EDITED_BY_USER:
            return getattr(self.control, name) or ""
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
            wrong_choice = prop.choices and type(value) is prop.type
            raise (ValueError if wrong_choice else TypeError)(f"{self.name}.{name}: {message}")
        self._values[name] = value
        apply_prop(self.control, self.type, name, value)
        request_update(self.control)


class Column(Component):
    spacing: int
    alignment: str
    horizontal_alignment: str
    expand: bool
    scroll: bool


class Row(Component):
    spacing: int
    alignment: str
    vertical_alignment: str
    expand: bool
    wrap: bool


class Label(Component):
    value: str
    size: int
    bold: bool
    expand: bool


class Button(Component):
    text: str
    disabled: bool
    expand: bool


class TextField(Component):
    value: str
    label: str
    hint: str
    password: bool
    disabled: bool
    expand: bool


COMPONENT_CLASSES: dict[str, type[Component]] = {
    c.__name__: c for c in (Column, Row, Label, Button, TextField)
}
