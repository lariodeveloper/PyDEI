"""PyDEI components: typed wrappers over Flet controls used by the user's code."""

from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from math import isfinite
from typing import TYPE_CHECKING, NoReturn

import flet as ft

from pydei.core import Color, Node, PropSpec, check_props, check_value, node_props, not_an_option

from . import screens
from .cells import cell_text
from .events import report_error
from .mask_edit import MaskEdit
from .numbers import rounded
from .radio_field import RadioField
from .renderer import apply_prop, flet_color
from .select_field import SearchField, SelectField, has_option
from .table import TableView
from .typed_field import TypedField
from .updates import call_on_loop, flush, is_enabled, reach, request_update, run_on_page

if TYPE_CHECKING:
    from .chart import ChartView
    from .form import Form

_OWN = frozenset({"name", "type"})
# Properties the user changes on screen: read back from the Flet control.
_EDITED_BY_USER = ("TextArea", "CheckBox")  # its value


class _ReadOnly(dict):
    """The sides of a spacing, a column or the options of a Select: changing one of them would
    not update the screen."""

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
    _owner: "Form"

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

    def _give_menu(self) -> None:
        """The right button opens the ContextMenu of `context_menu`."""
        if not self._values.get("context_menu") or isinstance(self._box.data, _HasMenu):
            return

        async def on_up(e: ft.TapEvent) -> None:
            menu = self._owner.components.get(self._values["context_menu"])
            if not isinstance(menu, ContextMenu) or not is_enabled(self._box):
                return
            table = self._control if isinstance(self._control, TableView) else None
            if table is not None:
                await table.point(e.local_position.y)
            at = e.global_position
            await menu._control.show(self._box.page, at.x, at.y)
            if table is not None:
                await table.keys.focus()

        self._box.data = _HasMenu()
        # With no color, what is empty would not take the mouse.
        inside = ft.Container(self._box.content, bgcolor=ft.Colors.TRANSPARENT)
        self._box.content = ft.GestureDetector(inside, on_secondary_tap_up=on_up)
        request_update(self._box)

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
        if name == "context_menu":
            self._give_menu()
        if name in ("visible", "selected_index"):
            call_on_loop(screens.sight_changed)


class _HasMenu:
    """In the data of a box whose right button opens a menu."""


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


class _Focusable:
    """What the code can give the focus to. Flet cannot give it to a CheckBox or a RadioGroup."""

    def focus(self) -> None:
        """Put the cursor in it, as if the user clicked it. It must be on the screen: in
        `on_show`, not in `on_load`."""
        target = self._control.keys if isinstance(self._control, TableView) else self._control

        async def give() -> None:
            flush()  # it may have just been enabled
            await target.focus()

        run_on_page(target, give)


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
    context_menu: str


class Row(_Visual):
    """Its components, side by side."""

    spacing: int
    alignment: str
    vertical_alignment: str
    wrap: bool
    disabled: bool
    scroll: bool
    context_menu: str


class Grid(_Visual):
    """Its components in columns of the same width, in as many lines as they need."""

    columns: int
    spacing: int
    run_spacing: int
    disabled: bool
    context_menu: str


class Stack(_Visual):
    """Its components on top of each other, each at its own place."""

    width: int
    height: int
    disabled: bool
    context_menu: str


class TabView(_Visual):
    """Pages the user changes by clicking their tabs."""

    selected_index: int
    disabled: bool
    context_menu: str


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


class FormView(_Visual):
    """The place of another form of the app: self.screen.form = Customers()"""

    _control: ft.Container
    _form: "Form | None" = None
    _made = False  # the form chosen in the designer is made once, when it comes into sight
    disabled: bool
    context_menu: str

    @property
    def form(self) -> "Form | None":
        """The form it shows. One that your code keeps comes back as the user left it."""
        return self._form

    @form.setter
    def form(self, value: "Form | None") -> None:
        self._place(value)
        call_on_loop(screens.sight_changed)

    def _place(self, value: "Form | None") -> None:
        from .dialog import Dialog  # they need this module
        from .form import Form

        where = f"{self.name}.form"
        if isinstance(value, Dialog):
            raise TypeError(f"{where}: {type(value).__name__} is a Dialog: open it with show()")
        if value is not None and not isinstance(value, Form):
            shown = f"the class: use {value.__name__}()" if isinstance(value, type) else repr(value)
            raise TypeError(f"{where}: expected a form, got {shown}")
        around = self._owner
        while around is not None:
            if around is value:
                raise ValueError(f"{where}: {type(value).__name__} would be inside itself")
            around = around.parent_form
        object.__setattr__(self, "_made", True)
        if value is self._form:
            return
        if self._form is not None:
            self._form._view = None
        if value is not None:
            if value._view is not None:
                value._view._place(None)
            value._view, value._page = self, self._owner._page
            screens.place(value, self)
        object.__setattr__(self, "_form", value)
        root = value._doc.form if value is not None else None
        self._control.content = value.controls[0] if value is not None else None
        self._control.bgcolor = flet_color(root.props.get("bgcolor")) if root else None
        request_update(self._control)

    def _make(self) -> None:
        name = self._values["form"]
        if self._made or not name:
            return
        object.__setattr__(self, "_made", True)
        try:
            self._place(screens.form_class(self._owner, name)())
        except Exception as exc:
            report_error(self._owner._page)(f"{self.name}.form", exc)


class Label(_WithText):
    """A text the user reads."""

    value: str
    size: int
    text_align: str
    max_lines: int | None
    context_menu: str


class Button(_Focusable, _WithText):
    """A button. `on_click` runs when the user clicks it."""

    text: str
    icon: str
    disabled: bool
    autofocus: bool
    default: bool
    cancel: bool
    result: str
    shortcut: str
    context_menu: str


class TextField(_Focusable, _WithText):
    """A line of text the user types. What was typed is in `value`; with a `mask`, without the
    punctuation, which `text` has."""

    _control: MaskEdit
    value: str
    mask: str
    label: str
    hint: str
    text_align: str
    password: bool
    read_only: bool
    max_length: int | None
    disabled: bool
    autofocus: bool

    @property
    def text(self) -> str:
        """What the field shows."""
        return self._control.value or ""

    @property
    def valid(self) -> bool:
        """False when the text does not fill the mask. An empty field is valid."""
        return self._control.valid

    def __dir__(self) -> list[str]:
        return [*super().__dir__(), "text", "valid"]

    def __getattr__(self, name: str) -> object:
        return self._control.raw if name == "value" else super().__getattr__(name)


class TextArea(_Focusable, _WithText):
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


class _Choice(_WithText):
    """One of the `options`: texts, or a dict with the text of each value."""

    _control: SelectField | SearchField | RadioField
    options: Sequence[str] | Mapping[Hashable, str]
    value: Hashable | None
    label: str
    disabled: bool
    autofocus: bool

    @property
    def text(self) -> str:
        """The text of the option chosen."""
        return self._control.text

    def __dir__(self) -> list[str]:
        return [*super().__dir__(), "text"]

    def __getattr__(self, name: str) -> object:
        return self._control.choice if name == "value" else super().__getattr__(name)

    def __setattr__(self, name: str, value: object) -> None:
        by_value = isinstance(self.options, Mapping)
        if name == "options" and isinstance(value, Mapping):
            for key, text in value.items():
                if key is None:
                    raise ValueError(
                        f"{self.name}.options: None cannot be a value: it is no choice"
                    )
                if not isinstance(text, str):
                    kind = type(text).__name__
                    raise TypeError(
                        f"{self.name}.options: the text of {key!r} is a {kind}, not a str"
                    )
        elif name == "value" and by_value:
            if value is not None and not has_option(self.options, value):
                raise ValueError(f"{self.name}.value: {not_an_option(value, self.options)}")
        else:
            super().__setattr__(name, value)
            return
        self._values[name] = _frozen(value)
        request_update(apply_prop(self._control, self._box, self.type, name, self._values))


class Select(_Focusable, _Choice):
    """A list to choose one of the `options`: texts, or a dict with the text of each value. The
    value chosen is in `value`, or None, and its text in `text`."""

    hint: str
    search: bool

    def __setattr__(self, name: str, value: object) -> None:
        if name == "search":
            raise AttributeError(f"{self.name}.search: set it in the designer")
        super().__setattr__(name, value)


class RadioGroup(_Choice):
    """The `options` all in sight, to choose one: texts, or a dict with the text of each value.
    The value chosen is in `value`, or None, and its text in `text`."""

    horizontal: bool


class _Typed(_WithText):
    """A field whose text means something, such as a date. The file has it as a text."""

    _control: TypedField
    _typed: tuple[str, ...]  # the properties with a value of this kind
    label: str
    hint: str
    read_only: bool
    disabled: bool
    autofocus: bool

    def _from_file(self, text: str) -> object:
        raise NotImplementedError

    def _to_file(self, name: str, value: object) -> str:
        raise NotImplementedError

    @property
    def valid(self) -> bool:
        """False when what was typed cannot be used, or is out of the limits: `value` is None."""
        return self._control.valid

    def __dir__(self) -> list[str]:
        return [*super().__dir__(), "valid"]

    def __getattr__(self, name: str) -> object:
        if name == "value":
            return self._control.typed
        found = super().__getattr__(name)
        return self._from_file(found) if found and name in self._typed else found

    def __setattr__(self, name: str, value: object) -> None:
        if name in self._typed and value is not None:
            value = self._to_file(name, value)
        super().__setattr__(name, value)


class DatePicker(_Focusable, _Typed):
    """A date the user types or chooses in a calendar. It is in `value`, or None."""

    _typed = ("value", "min_date", "max_date")
    value: date | None
    min_date: date | None
    max_date: date | None

    def _from_file(self, text: str) -> date:
        return date.fromisoformat(text)

    def _to_file(self, name: str, value: object) -> str:
        if not isinstance(value, date):
            kind = type(value).__name__
            raise TypeError(f"{self.name}.{name}: expected a datetime.date, got {kind}")
        return (value.date() if isinstance(value, datetime) else value).isoformat()


class NumberField(_Focusable, _Typed):
    """A number the user types. It is in `value` as a Decimal, or None."""

    _typed = ("value", "min_value", "max_value")
    value: Decimal | None
    min_value: Decimal | None
    max_value: Decimal | None
    decimals: int
    thousands: bool
    prefix: str
    suffix: str
    text_align: str

    def _from_file(self, text: str) -> Decimal:
        return Decimal(text)

    def _to_file(self, name: str, value: object) -> str:
        if not isinstance(value, int | float | Decimal) or isinstance(value, bool):
            kind = type(value).__name__
            raise TypeError(f"{self.name}.{name}: expected a number, got {kind}")
        try:
            found = Decimal(str(value))
            if not found.is_finite():
                raise InvalidOperation
            if name == "value":  # what the field shows
                found = rounded(found, self.decimals)
        except InvalidOperation:
            message = f"{value} is not a number the field can show"
            raise ValueError(f"{self.name}.{name}: {message}") from None
        return f"{found:f}"


class Image(_Visual):
    """A picture: a file of the assets folder, or a web address."""

    src: str
    fit: str
    semantics_label: str
    context_menu: str


def _list_of_rows(name: str, value: object) -> list[tuple[object, ...]]:
    if not isinstance(value, Iterable) or isinstance(value, str | bytes | Mapping):
        raise TypeError(f"{name}.rows: expected a list of rows, got {type(value).__name__}")
    rows = []
    for row in value:
        if not isinstance(row, Iterable) or isinstance(row, str | bytes | Mapping):
            raise TypeError(f"{name}.rows: each row must be a list of values, not {row!r}")
        rows.append(tuple(row))
    return rows


class Table(_Focusable, _Visual):
    """Rows of values in `columns`. Put the data in `rows`; the row chosen is in `selected_index`.
    The number of a row is always the one it has in `rows`, in any order on screen."""

    _control: TableView
    _row_color: Callable[[Sequence[object]], str | None] | None = None
    columns: Sequence[Mapping[str, object]]
    height: int
    disabled: bool
    autofocus: bool
    multi_select: bool
    page_size: int
    context_menu: str

    def __dir__(self) -> list[str]:
        return [*super().__dir__(), "rows", "selected_index", "checked_rows", "row_color"]

    @property
    def rows(self) -> Sequence[Sequence[object]]:
        """What the table shows. Assign the whole list: table.rows = [["Ana", 30], ["Bia", 31]]"""
        return self._control.rows

    @rows.setter
    def rows(self, value: Iterable[Sequence[object]]) -> None:
        rows = _list_of_rows(self.name, value)
        for i, row in enumerate(rows):
            count, columns = len(row), len(self.columns)
            if count > columns:
                message = f"row {i} has {count} values, for {columns} columns"
                raise ValueError(f"{self.name}.rows: {message}")
        self._control.set_rows(tuple(rows), self._colors(rows, self._row_color))

    @property
    def row_color(self) -> Callable[[Sequence[object]], str | None] | None:
        """A function that gives the color of the text of each row, or None for the usual one:
        table.row_color = lambda row: "error" if row[1] < 0 else None"""
        return self._row_color

    @row_color.setter
    def row_color(self, value: Callable[[Sequence[object]], str | None] | None) -> None:
        if value is not None and not callable(value):
            kind = type(value).__name__
            raise TypeError(f"{self.name}.row_color: expected a function, got {kind}")
        self._control.set_colors(self._colors(self.rows, value))
        object.__setattr__(self, "_row_color", value)

    def _colors(
        self, rows: Sequence[Sequence[object]], function: Callable | None
    ) -> list[str | None]:
        """Now, and not when a row shows: an error stops the user's own method."""
        found = [function(row) if function else None for row in rows]
        for color in {*found}:
            if message := check_value(PropSpec("row_color", Color, None), color):
                raise ValueError(f"{self.name}.row_color: {message}")
        return [flet_color(color) for color in found]

    def _check_row(self, name: str, value: object) -> None:
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError(f"{self.name}.{name}: expected int, got {type(value).__name__}")
        if not 0 <= value < len(self.rows):
            raise ValueError(f"{self.name}.{name}: there is no row {value}")

    @property
    def checked_rows(self) -> tuple[int, ...]:
        """The numbers of the rows with a check mark, from 0. It needs `multi_select`."""
        return tuple(sorted(self._control.checked))

    @checked_rows.setter
    def checked_rows(self, value: Iterable[int]) -> None:
        if not isinstance(value, Iterable):
            kind = type(value).__name__
            raise TypeError(f"{self.name}.checked_rows: expected a list of rows, got {kind}")
        rows = [*value]
        if rows and not self.multi_select:
            raise ValueError(f"{self.name}.checked_rows: turn on multi_select first")
        for row in rows:
            self._check_row("checked_rows", row)
        self._control.set_checked({*rows})

    @property
    def selected_index(self) -> int | None:
        """The number of the selected row, from 0, or None."""
        return self._control.selected

    @selected_index.setter
    def selected_index(self, value: int | None) -> None:
        if value is not None:
            self._check_row("selected_index", value)
            self._control.open_page_of(value)
        self._control.select(value)
        run_on_page(self._control, self._control.show_selected)


class Chart(_Visual):
    """Bars, lines or a pie. Put the data in `rows`: a label, and a number for each of the
    `series`. A pie shows the first number, with a slice for each row."""

    _control: "ChartView"
    _rows: tuple[tuple[object, ...], ...] = ()
    kind: str
    series: Sequence[str]
    legend: bool
    height: int
    semantics_label: str
    context_menu: str

    def __dir__(self) -> list[str]:
        return [*super().__dir__(), "rows"]

    def __setattr__(self, name: str, value: object) -> None:
        if name == "kind" and value == "pie":
            self._check_pie(self._rows)
        super().__setattr__(name, value)

    @property
    def rows(self) -> Sequence[Sequence[object]]:
        """What the chart shows. Assign the whole list: chart.rows = [["Jan", 1200, 800]]"""
        return self._rows

    @rows.setter
    def rows(self, value: Iterable[Sequence[object]]) -> None:
        rows = _list_of_rows(self.name, value)
        most = max(len(self.series), 1)
        for i, row in enumerate(rows):
            if not row:
                raise ValueError(f"{self.name}.rows: row {i} is empty")
            if len(row) - 1 > most:
                message = f"row {i} has {len(row) - 1} numbers, for {most} series"
                raise ValueError(f"{self.name}.rows: {message}")
            for number in row[1:]:
                if number is None:
                    continue
                if not isinstance(number, int | float | Decimal) or isinstance(number, bool):
                    raise TypeError(f"{self.name}.rows: expected a number, got {number!r}")
                if not isfinite(number):
                    raise ValueError(f"{self.name}.rows: {number} cannot be drawn")
        if self.kind == "pie":
            self._check_pie(rows)
        object.__setattr__(self, "_rows", tuple(rows))
        self._control.rows = tuple((_label(row[0]), row[1:]) for row in rows)
        self._control.draw()
        request_update(self._control)

    def _check_pie(self, rows: Iterable[Sequence[object]]) -> None:
        for label, *numbers in rows:
            if numbers and (numbers[0] or 0) < 0:
                raise ValueError(f"{self.name}: a pie cannot show {numbers[0]}, of {label!r}")


def _label(value: object) -> str:
    return cell_text(value, {"format": "date"})


class ProgressBar(_Visual):
    """How much of a work is done: `value`, from 0 to `max`. A `def` method can change it while it
    works."""

    value: float
    max: float
    indeterminate: bool
    color: str | None
    semantics_label: str


class MenuBar(Component):
    """The menus of the form, side by side at its top."""

    bgcolor: str | None
    disabled: bool
    visible: bool


class Menu(Component):
    """Items that open under a text of a MenuBar, or beside an item."""

    text: str
    icon: str
    disabled: bool
    visible: bool


class MenuItem(Component):
    """A command. `on_click` runs when the user clicks it, or types its `shortcut`."""

    text: str
    icon: str
    shortcut: str
    checked: bool
    disabled: bool
    visible: bool


class Separator(Component):
    """A line between the items of a menu, or between the buttons of a ToolBar."""

    visible: bool


class ContextMenu(Component):
    """What the right button opens in the components with its name in `context_menu`."""


class ToolBar(_Visual):
    """Its components side by side. The buttons have no background."""

    spacing: int
    disabled: bool
    context_menu: str


class StatusBar(_Visual):
    """Its components side by side, at the bottom of the window."""

    spacing: int
    disabled: bool
    context_menu: str


_LAYOUTS = (Column, Row, Grid, Stack, FormView, TabView, Tab)
_CONTROLS = (Label, Button, TextField, TextArea, CheckBox, Select, DatePicker, NumberField)
_CONTROLS += (RadioGroup, Image, Table, ProgressBar, Chart)
_MENUS = (MenuBar, Menu, MenuItem, Separator, ContextMenu, ToolBar, StatusBar)
COMPONENT_CLASSES: dict[str, type[Component]] = {
    c.__name__: c for c in _LAYOUTS + _CONTROLS + _MENUS
}
