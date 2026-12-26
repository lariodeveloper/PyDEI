"""Naming rules for forms, classes, components and event methods."""

import re

from pydei.core import FormDocument, is_valid_name

_FORM_NAME = re.compile(r"[a-z][a-z0-9_]*")


def is_valid_form_name(name: str) -> bool:
    return bool(_FORM_NAME.fullmatch(name)) and is_valid_name(name)


def pascal_case(snake: str) -> str:
    return "".join(part.capitalize() for part in snake.split("_"))


def user_class_name(form_name: str) -> str:
    return pascal_case(form_name)


def ui_class_name(form_name: str) -> str:
    return pascal_case(form_name) + "UI"


def next_component_name(doc: FormDocument, type_name: str) -> str:
    return next_name({n.name for n in doc.iter_nodes()}, type_name.lower())


def next_name(used: set[str], base: str) -> str:
    """`base` with the first number that makes it free."""
    i = 1
    while f"{base}{i}" in used:
        i += 1
    return f"{base}{i}"


def default_handler_name(component_name: str, event: str) -> str:
    return f"on_{component_name}_{event.removeprefix('on_')}"
