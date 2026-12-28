"""Validation of a form document (spec 4.4)."""

import keyword
import re
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from itertools import islice
from typing import Literal

from .model import SCHEMA_VERSION, FormDocument, Node
from .registry import (
    COLOR_ROLES,
    COLUMN_FIELDS,
    COLUMN_FORMATS,
    MASK_SLOTS,
    ROOTS,
    SIDES,
    TEXT_ALIGN,
    Color,
    Columns,
    Date,
    FormName,
    IconName,
    Mask,
    MenuName,
    Number,
    Options,
    PropSpec,
    Shortcut,
    Spacing,
    can_contain,
    get_spec,
    node_props,
)

# Attributes and methods of pydei.runtime.Form that a component must not shadow.
RESERVED_NAMES = frozenset({"components", "controls", "handler", "page", "parent_form"})
_OPTIONS_SHOWN = 10  # in an error
_DIALOG_NAMES = frozenset({"close", "show", "show_async"})  # and of Dialog


@dataclass(frozen=True)
class Issue:
    severity: Literal["error", "warning"]
    path: str
    message: str


def is_valid_name(name: str, root_type: str = "Form") -> bool:
    """`root_type`: of the form the component is in."""
    return (
        name.isidentifier()
        and not keyword.iskeyword(name)
        and not keyword.issoftkeyword(name)
        and name not in RESERVED_NAMES
        and not (root_type == "Dialog" and name in _DIALOG_NAMES)
        and not name.startswith(("_", "on_"))
    )


def _is_name(name: str) -> bool:
    return name.isidentifier() and not keyword.iskeyword(name)


def is_valid_method_name(name: str) -> bool:
    return _is_name(name)


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _check_spacing(value: object) -> str | None:
    if not isinstance(value, int | dict) or isinstance(value, bool):
        return f"expected a number or a dict of sides, got {type(value).__name__}"
    for side in value if isinstance(value, dict) else ():
        if side not in SIDES:
            return f"{side!r} is not one of: {', '.join(SIDES)}"
    sizes = value.values() if isinstance(value, dict) else [value]
    if not all(_is_int(size) and size >= 0 for size in sizes):
        return "each side must be a whole number, 0 or more"
    return None


def _check_date(value: object) -> str | None:
    if not isinstance(value, str):
        return f"expected a date, got {type(value).__name__}"
    try:
        if re.fullmatch(r"\d{4}-\d\d-\d\d", value, re.ASCII):
            date.fromisoformat(value)
            return None
    except ValueError:  # such as February 30
        pass
    return f"{value!r} is not a date: use YYYY-MM-DD, such as 2026-12-31"


def _check_mask(value: object) -> str | None:
    if not isinstance(value, str):
        return f"expected a mask, got {type(value).__name__}"
    for c in value:
        if c not in MASK_SLOTS and (c.isalnum() or not c.isprintable()):
            return f"{c!r} cannot be in a mask: use 0, L, A, | and punctuation"
    if value and not all(set(mask) & set(MASK_SLOTS) for mask in value.split("|")):
        return "a mask must have at least one 0, L or A"
    return None


def _check_number(value: object) -> str | None:
    if not isinstance(value, str):
        return f"expected a number in a text, got {type(value).__name__}"
    if re.fullmatch(r"-?\d+(\.\d+)?", value, re.ASCII):
        return None
    return f"{value!r} is not a number: use a dot, such as 1234.50"


def shortcut_text(key: str, ctrl: bool = False, alt: bool = False, shift: bool = False) -> str:
    """The keys as a Shortcut has them, valid or not."""
    held = [name for name, down in (("Ctrl", ctrl), ("Alt", alt), ("Shift", shift)) if down]
    return "+".join([*held, key[:1].upper() + key[1:].lower()])


def _check_shortcut(value: object) -> str | None:
    if not isinstance(value, str):
        return f"expected a shortcut, got {type(value).__name__}"
    if value in ("", "Insert", "Delete"):
        return None
    # Ctrl and Alt together are AltGr, which writes characters.
    if not re.fullmatch(
        r"(Ctrl\+|Alt\+)(Shift\+)?[A-Z0-9]|(Ctrl\+|Alt\+)?(Shift\+)?F([1-9]|1[0-2])", value
    ):
        return (
            f"{value!r} is not a shortcut: use Ctrl or Alt with a letter or a number, or F1 to F12"
        )
    if value == "Alt+F4" or re.fullmatch(r"Ctrl\+[ACVXYZ]", value):
        return f"Windows already uses {value}"
    return None


def _check_options(value: object) -> str | None:
    if not isinstance(value, list | tuple):
        return f"expected a list of texts, got {type(value).__name__}"
    for i, option in enumerate(value):
        if not isinstance(option, str) or not option.strip() or len(option.splitlines()) > 1:
            return "each option must be a text"
        if option in value[:i]:
            return f"{option!r} is repeated"
    return None


def _check_columns(value: object) -> str | None:
    if not isinstance(value, list | tuple):
        return f"expected a list of columns, got {type(value).__name__}"
    for column in value:
        if not isinstance(column, dict) or "title" not in column:
            return "each column must be like {'title': 'Name'}"
        for name in column:
            if name not in COLUMN_FIELDS:
                return f"{name!r} is not one of: {', '.join(COLUMN_FIELDS)}"
        title, width, align, kind, decimals = (column.get(name) for name in COLUMN_FIELDS)
        if not isinstance(title, str) or len(title.splitlines()) > 1:
            return "a title must be a text in one line"
        if width is not None and not (_is_int(width) and width > 0):
            return "a width must be a whole number, 1 or more"
        if align is not None and align not in TEXT_ALIGN:
            return f"{align!r} is not one of: {', '.join(TEXT_ALIGN)}"
        if kind is not None and kind not in COLUMN_FORMATS:
            return f"{kind!r} is not one of: {', '.join(COLUMN_FORMATS)}"
        if decimals is not None and not (_is_int(decimals) and 0 <= decimals <= 20):
            return "decimals must be a whole number, from 0 to 20"
    return None


def spacing_sides(value: int | dict[str, int]) -> tuple[int, int, int, int]:
    """A spacing as left, top, right and bottom."""
    if isinstance(value, int):
        return (value,) * 4
    return tuple(value.get(side, 0) for side in SIDES)


def check_value(prop: PropSpec, value: object) -> str | None:
    """Return an error message if `value` does not fit `prop`, else None."""
    if value is None and prop.default is None:
        return None
    if prop.type is Spacing:
        return _check_spacing(value)
    if prop.type is Date:
        return _check_date(value)
    if prop.type is FormName:
        if not isinstance(value, str):
            return f"expected the name of a form, got {type(value).__name__}"
        return f"{value!r} is not the name of a form" if value and not _is_name(value) else None
    if prop.type is MenuName:
        if not isinstance(value, str):
            return f"expected the name of a menu, got {type(value).__name__}"
        return f"{value!r} is not the name of a menu" if value and not _is_name(value) else None
    if prop.type is IconName:
        if not isinstance(value, str):
            return f"expected the name of an icon, got {type(value).__name__}"
        ok = re.fullmatch("[a-z0-9_]*", value)
        return None if ok else f"{value!r} is not the name of an icon, such as add_circle"
    if prop.type is Shortcut:
        return _check_shortcut(value)
    if prop.type is Mask:
        return _check_mask(value)
    if prop.type is Number:
        return _check_number(value)
    if prop.type is Options:
        return _check_options(value)
    if prop.type is Columns:
        return _check_columns(value)
    if prop.type is Color:
        if not isinstance(value, str):
            return f"expected a color, got {type(value).__name__}"
        if value in COLOR_ROLES or re.fullmatch("#[0-9a-fA-F]{6}", value):
            return None
        return f"{value!r} is not a color: use #RRGGBB or a theme color such as primary"
    if prop.type is float:
        ok = isinstance(value, int | float) and not isinstance(value, bool)
    elif prop.type is int:
        ok = _is_int(value)
    else:
        ok = type(value) is prop.type
    if not ok:
        return f"expected {prop.type.__name__}, got {type(value).__name__}"
    if prop.choices and value not in prop.choices:
        return f"{value!r} is not one of: {', '.join(prop.choices)}"
    if prop.minimum is not None and value < prop.minimum:
        return f"must be {prop.minimum} or more"
    return None


def check_props(type_name: str, props: Mapping[str, object]) -> str | None:
    """The rule between properties: the value of a Select or of a RadioGroup is one of its
    options, and the ones of a DatePicker and of a NumberField are between their limits."""
    value = props.get("value")
    if type_name == "DatePicker" and value is not None:  # these texts are in the order of the dates
        low, high = props.get("min_date"), props.get("max_date")
        if low is not None and value < low:
            return f"{value} is before the min_date, {low}"
        if high is not None and value > high:
            return f"{value} is after the max_date, {high}"
    if type_name == "NumberField" and value is not None:
        low, high = props.get("min_value"), props.get("max_value")
        if low is not None and Decimal(value) < Decimal(low):
            return f"{value} is less than the min_value, {low}"
        if high is not None and Decimal(value) > Decimal(high):
            return f"{value} is more than the max_value, {high}"
    has_options = type_name in ("Select", "RadioGroup")
    if not has_options or value is None or value in (props.get("options") or ()):
        return None
    return not_an_option(value, props.get("options") or ())


def not_an_option(value: object, options: Iterable[object]) -> str:
    """The error, with the options: a letter or another language can be the whole difference."""
    names = [str(option) for option in islice(options, _OPTIONS_SHOWN + 1)]
    if len(names) > _OPTIONS_SHOWN:
        names[-1] = "..."
    return f"{value!r} is not one of the options: {', '.join(names) or 'there are none'}"


def validate(doc: FormDocument, *, form_name: str | None = None) -> list[Issue]:
    """Check the document. `form_name` (the file's base name) is accepted as the form's name."""
    issues: list[Issue] = []

    def error(path: str, message: str) -> None:
        issues.append(Issue("error", path, message))

    def warning(path: str, message: str) -> None:
        issues.append(Issue("warning", path, message))

    if doc.schema_version > SCHEMA_VERSION:
        error("schema_version", "File created by a newer version of PyDEI")
    elif doc.schema_version != SCHEMA_VERSION:
        error("schema_version", f"Unsupported schema version {doc.schema_version}")
    if doc.form.type not in ROOTS:
        error("form.type", f"Root component must be a {' or '.join(ROOTS)}, not {doc.form.type}")

    ids: set[str] = set()
    names: set[str] = set()

    def visit(node: Node, path: str, parent_type: str | None = None) -> None:
        try:
            uuid.UUID(node.id)
        except ValueError:
            error(f"{path}.id", f"Invalid id {node.id!r}: expected a UUID")
        if node.id in ids:
            error(f"{path}.id", f"Duplicate id {node.id}")
        ids.add(node.id)

        allowed = node is doc.form and node.name == form_name
        if not allowed and not is_valid_name(node.name, doc.form.type):
            error(f"{path}.name", f"Invalid name {node.name!r}")
        if node.name in names:
            error(f"{path}.name", f"Duplicate name {node.name!r}")
        names.add(node.name)

        spec = get_spec(node.type)
        if spec is None:
            warning(path, f"Unknown component type {node.type!r}")
        else:
            if node.children and not spec.is_container:
                error(f"{path}.children", f"{node.type} cannot have children")
            if parent_type and not can_contain(parent_type, node.type):
                error(path, f"{node.type} cannot be in a {parent_type}")
            invalid = False
            props = {p.name: p for p in node_props(node.type, parent_type)}
            for name, value in node.props.items():
                prop = props.get(name)
                if prop is None:
                    warning(f"{path}.props.{name}", f"Unknown property {name!r} for {node.type}")
                elif message := check_value(prop, value):
                    invalid = True
                    error(f"{path}.props.{name}", message)
            if not invalid and (message := check_props(node.type, node.props)):
                warning(f"{path}.props.value", message)
            for event in node.events:
                if event not in spec.events:
                    warning(f"{path}.events.{event}", f"Unknown event {event!r} for {node.type}")
        for event, method in node.events.items():
            if not is_valid_method_name(method):
                error(f"{path}.events.{event}", f"Invalid method name {method!r}")

        for i, child in enumerate(node.children):
            visit(child, f"{path}.children[{i}]", node.type)

    visit(doc.form, "form")
    menus = {node.name for node in doc.iter_nodes() if node.type == "ContextMenu"}
    for node in doc.iter_nodes():
        menu = node.props.get("context_menu")
        if menu and menu not in menus:
            warning(f"{node.name}.context_menu", f"There is no ContextMenu {menu!r}")
    return issues
