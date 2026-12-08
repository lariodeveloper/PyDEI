"""Validation of a form document (spec 4.4)."""

import keyword
import uuid
from dataclasses import dataclass
from typing import Literal

from .model import SCHEMA_VERSION, FormDocument, Node
from .registry import PropSpec, get_spec

# Attributes and methods of pydei.runtime.Form that a component must not shadow.
RESERVED_NAMES = frozenset({"components", "controls", "handler", "load_event", "page"})


@dataclass(frozen=True)
class Issue:
    severity: Literal["error", "warning"]
    path: str
    message: str


def is_valid_name(name: str) -> bool:
    return (
        name.isidentifier()
        and not keyword.iskeyword(name)
        and not keyword.issoftkeyword(name)
        and name not in RESERVED_NAMES
        and not name.startswith(("_", "on_"))
    )


def is_valid_method_name(name: str) -> bool:
    return name.isidentifier() and not keyword.iskeyword(name)


def check_value(prop: PropSpec, value: object) -> str | None:
    """Return an error message if `value` does not fit `prop`, else None."""
    if prop.type is float:
        ok = isinstance(value, int | float) and not isinstance(value, bool)
    elif prop.type is int:
        ok = isinstance(value, int) and not isinstance(value, bool)
    else:
        ok = type(value) is prop.type
    if not ok:
        return f"expected {prop.type.__name__}, got {type(value).__name__}"
    if prop.choices and value not in prop.choices:
        return f"{value!r} is not one of: {', '.join(prop.choices)}"
    return None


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
    if doc.form.type != "Form":
        error("form.type", f"Root component must be a Form, not {doc.form.type}")

    ids: set[str] = set()
    names: set[str] = set()

    def visit(node: Node, path: str) -> None:
        try:
            uuid.UUID(node.id)
        except ValueError:
            error(f"{path}.id", f"Invalid id {node.id!r}: expected a UUID")
        if node.id in ids:
            error(f"{path}.id", f"Duplicate id {node.id}")
        ids.add(node.id)

        allowed = node is doc.form and node.name == form_name
        if not allowed and not is_valid_name(node.name):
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
            for name, value in node.props.items():
                prop = spec.prop(name)
                if prop is None:
                    warning(f"{path}.props.{name}", f"Unknown property {name!r} for {node.type}")
                elif message := check_value(prop, value):
                    error(f"{path}.props.{name}", message)
            for event in node.events:
                if event not in spec.events:
                    warning(f"{path}.events.{event}", f"Unknown event {event!r} for {node.type}")
        for event, method in node.events.items():
            if not is_valid_method_name(method):
                error(f"{path}.events.{event}", f"Invalid method name {method!r}")

        for i, child in enumerate(node.children):
            visit(child, f"{path}.children[{i}]")

    visit(doc.form, "form")
    return issues
