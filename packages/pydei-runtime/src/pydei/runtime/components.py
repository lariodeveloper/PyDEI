"""PyDEI components: typed wrappers over Flet controls used by the user's code."""

from collections.abc import Iterable, Mapping, Sequence
from datetime import date, datetime
from typing import NoReturn

import flet as ft

from pydei.core import Node, PropSpec, check_props, check_value, node_props

from .date_field import DateField
from .renderer import apply_prop
from .table import TableView
from .updates import is_enabled, reach, request_update, run_on_page

_OWN = frozenset({"name", "type"})
# Properties the user changes on screen: read back from the Flet control.
_EDITED_BY_USER = ("TextField", "TextArea", "CheckBox", "Select")  # its value


class _ReadOnly(dict):
    """The sides of a spacing, or a column: changing one of them would not update the screen."""

    def _read_only(self, *args: object, **kwargs: object) -> NoReturn:
        raise TypeError("Assign the whole property, as in: label.margin = {'left': 8}")

    __setitem__ = __delitem__ = update = pop = popitem = clear = setdefault = __ior__ = _read_only


def _frozen(value: object) -> object:
    if isinstance(value, dict):
        return _ReadOnly(value)
    return tuple(map(_frozen, value)) if isinstance(value, list | tuple) else value


class Component:
    """Assigning a property updates the screen. The Flet control is in `.control`."""

    name: str
    type: str
    _control: ft.Control
    _box: ft.Control
    _props: dict[str, PropSpec]
    _parent_type: str | None
    _values: dict[str, object]

    def __init__(
        self, node: Node, control: ft.Control, box: ft.Control, parent_type: str | None = None
    ) -> None:
        props = node_props(node.type, parent_type)
        values = {p.name: _frozen(node.props.get(p.name, p.default)) for p in props}
        object.__setattr__(self, "_props", {p.name: p for p in props})
        object.__setattr__(self, "_parent_type", parent_type)
        object.__setattr__(self, "_values", values)
        object.__setattr__(self, "name", node.name)
        object.__setattr__(self, "type", node.type)
        object.__setattr__(self, "_control", control)
        object.__setattr__(self, "_box", box)

    def __getattr__(self, name: str) -> object:
        values = object.__getattribute__(self, "_values")
        if name == "value" and self.type in _EDITED_BY_USER:
            value = self._control.value
            return self._props["value"].default if value is None else value
        if name == "selected_index" and name in values:
            return self._control.selected_index
        if name in values:
            return values[name]
        raise AttributeError(f"{type(self).__name__} has no attribute {name!r}")

    @property
    def control(self) -> ft.Control:
        """The Flet control. What an event method changes in it shows when the method ends."""
        reach(self._box)
        return self._control

    def _usable(self) -> bool:
        """Whether the user can click it. Before it is on screen, its box is not its parent."""
        return is_enabled(self._control) and is_enabled(self._box)

    def __dir__(self) -> list[str]:
        """The name and the properties: what a debugger shows inside the component."""
        return ["name", *self._values]

    def __repr__(self) -> str:
        """The name and the properties that aren't the default ones."""
        shown = {"name": self.name}
        for prop in self._props.values():
            value = getattr(self, prop.name)
            if value != prop.default:
                shown[prop.name] = value
        if shown.get("password") and "value" in shown:
            shown["value"] = "***"  # a repr ends up in logs
        return f"{self.type}({', '.join(f'{k}={v!r}' for k, v in shown.items())})"

    def __setattr__(self, name: str, value: object) -> None:
        if name in _OWN or isinstance(getattr(type(self), name, None), property):
            object.__setattr__(self, name, value)
            return
        prop = self._props.get(name)
        if prop is None:
            if name in _Visual.__annotations__ and self._parent_type:
                where = f" in a {self._parent_type}"
                raise AttributeError(f"{self.name} has no property {name!r}{where}")
            raise AttributeError(f"{self.type} has no property {name!r}")
        if message := check_value(prop, value):
            wrong_type = message.startswith("expected")
            raise (TypeError if wrong_type else ValueError)(f"{self.name}.{name}: {message}")
        if name == "value" and (message := check_props(self.type, self._values | {name: value})):
            raise ValueError(f"{self.name}.{name}: {message}")
        self._values[name] = _frozen(value)
        request_update(apply_prop(self._control, self._box, self.type, name, self._values))
        if self.type == "Tab" and name == "label":
            request_update(self._box.data)  # the header is not in the box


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
    column_span: int  # in a Grid
    left: int | None  # and the next ones, in a Stack
    top: int | None
    right: int | None
    bottom: int | None


class _WithText(_Visual):
    color: str | None
    font_family: str
    size: int | None
    bold: bool
    italic: bool
    semantics_label: str


class Column(_Visual):
    """Its components, one under the other."""

    spacing: int
    alignment: str
    horizontal_alignment: str
    disabled: bool
    scroll: bool


class Row(_Visual):
    """Its components, side by side."""

    spacing: int
    alignment: str
    vertical_alignment: str
    wrap: bool
    disabled: bool
    scroll: bool


class Grid(_Visual):
    """Its components in columns of the same width, in as many lines as they need."""

    columns: int
    spacing: int
    run_spacing: int
    disabled: bool


class Stack(_Visual):
    """Its components on top of each other, each at its own place."""

    width: int
    height: int
    disabled: bool


class TabView(_Visual):
    """Pages the user changes by clicking their tabs."""

    selected_index: int
    disabled: bool


class Tab(Component):
    """A page of a TabView: its components, one under the other."""

    label: str
    spacing: int
    alignment: str
    horizontal_alignment: str
    padding: int | dict[str, int]
    bgcolor: str | None
    disabled: bool
    scroll: bool


class Label(_WithText):
    """A text the user reads."""

    value: str
    size: int
    text_align: str
    max_lines: int | None


class Button(_WithText):
    """A button. `on_click` runs when the user clicks it."""

    text: str
    disabled: bool
    autofocus: bool
    default: bool
    cancel: bool
    result: str


class TextField(_WithText):
    """A line of text the user types. What was typed is in `value`."""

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
    """A text of many lines the user types. What was typed is in `value`."""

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
    """A box the user checks. `value` is True when it is checked."""

    value: bool
    label: str
    disabled: bool
    autofocus: bool


class Select(_WithText):
    """A list to choose one of the `options`. The one chosen is in `value`, or None."""

    options: Sequence[str]
    value: str | None
    label: str
    hint: str
    disabled: bool
    autofocus: bool


_DATES = ("value", "min_date", "max_date")


class DatePicker(_WithText):
    """A date the user types or chooses in a calendar. It is in `value`, or None."""

    _control: DateField
    value: date | None
    min_date: date | None
    max_date: date | None
    label: str
    hint: str
    read_only: bool
    disabled: bool
    autofocus: bool

    @property
    def valid(self) -> bool:
        """False when what was typed is not a date, or is out of the limits: `value` is None."""
        return self._control.valid

    def __dir__(self) -> list[str]:
        return [*super().__dir__(), "valid"]

    def __getattr__(self, name: str) -> object:
        if name == "value":
            return self._control.day
        found = super().__getattr__(name)
        return date.fromisoformat(found) if found and name in _DATES else found

    def __setattr__(self, name: str, value: object) -> None:
        if name in _DATES and value is not None:
            if not isinstance(value, date):
                kind = type(value).__name__
                raise TypeError(f"{self.name}.{name}: expected a datetime.date, got {kind}")
            value = (value.date() if isinstance(value, datetime) else value).isoformat()
        super().__setattr__(name, value)


class Image(_Visual):
    """A picture: a file of the assets folder, or a web address."""

    src: str
    fit: str
    semantics_label: str


class Table(_Visual):
    """Rows of text in `columns`. Put the data in `rows`; the row chosen is in `selected_index`."""

    _control: TableView
    columns: Sequence[Mapping[str, object]]
    height: int
    disabled: bool
    autofocus: bool

    def __dir__(self) -> list[str]:
        return [*super().__dir__(), "rows", "selected_index"]

    @property
    def rows(self) -> Sequence[Sequence[object]]:
        """What the table shows. Assign the whole list: table.rows = [["Ana", 30], ["Bia", 31]]"""
        return self._control.rows

    @rows.setter
    def rows(self, value: Iterable[Sequence[object]]) -> None:
        if not isinstance(value, Iterable) or isinstance(value, str | bytes | Mapping):
            kind = type(value).__name__
            raise TypeError(f"{self.name}.rows: expected a list of rows, got {kind}")
        rows = []
        for i, row in enumerate(value):
            if not isinstance(row, Iterable) or isinstance(row, str | bytes | Mapping):
                raise TypeError(f"{self.name}.rows: each row must be a list of values, not {row!r}")
            rows.append(tuple(row))
            count, columns = len(rows[-1]), len(self.columns)
            if count > columns:
                message = f"row {i} has {count} values, for {columns} columns"
                raise ValueError(f"{self.name}.rows: {message}")
        self._control.set_rows(tuple(rows))
        request_update(self._control)
        request_update(self._control.list)

    @property
    def selected_index(self) -> int | None:
        """The number of the selected row, from 0, or None."""
        return self._control.selected

    @selected_index.setter
    def selected_index(self, value: int | None) -> None:
        if value is not None:
            if not isinstance(value, int) or isinstance(value, bool):
                kind = type(value).__name__
                raise TypeError(f"{self.name}.selected_index: expected int, got {kind}")
            if not 0 <= value < len(self.rows):
                raise ValueError(f"{self.name}.selected_index: there is no row {value}")
        self._control.select(value)
        run_on_page(self._control, self._control.show_selected)


_LAYOUTS = (Column, Row, Grid, Stack, TabView, Tab)
_CONTROLS = (Label, Button, TextField, TextArea, CheckBox, Select, DatePicker, Image, Table)
COMPONENT_CLASSES: dict[str, type[Component]] = {c.__name__: c for c in _LAYOUTS + _CONTROLS}
