"""Deterministic .pydeiform serialization (spec 4.3)."""

import json
from pathlib import Path
from typing import Any

from .model import FormDocument, Node
from .registry import COLUMN_FIELDS, SIDES, Columns, Spacing, get_spec
from .validation import Issue, validate


class FormError(Exception):
    """A form could not be read. `issues` lists the validation errors, if any."""

    def __init__(self, issues: Any) -> None:
        if isinstance(issues, str):
            self.issues = []
            message = issues
        else:
            self.issues = list(issues)
            message = "; ".join(f"{i.path}: {i.message}" for i in self.issues)
        super().__init__(message)


def _is_default(type_name: str, name: str, value: Any) -> bool:
    spec = get_spec(type_name)
    prop = spec.prop(name) if spec else None
    if isinstance(value, list):
        value = tuple(value)
    return prop is not None and type(value) is type(prop.default) and value == prop.default


def _written(type_name: str, name: str, value: Any) -> Any:
    """The value as it goes to the file: the sides of a spacing, and the fields of a
    column, have a fixed order."""
    spec = get_spec(type_name)
    prop = spec.prop(name) if spec else None
    if prop is not None and prop.type is Spacing and isinstance(value, dict):
        return dict(sorted(value.items(), key=lambda side: SIDES.index(side[0])))
    if prop is not None and prop.type is Columns:
        return [
            {name: column[name] for name in COLUMN_FIELDS if name in column} for column in value
        ]
    return value


def _sorted(values: dict[str, Any]) -> dict[str, Any]:
    return {k: values[k] for k in sorted(values)}


def _node(node: Node) -> dict[str, Any]:
    return {
        "id": node.id,
        "type": node.type,
        "name": node.name,
        "props": {
            k: _written(node.type, k, v)
            for k, v in sorted(node.props.items())
            if not _is_default(node.type, k, v)
        },
        "events": _sorted(node.events),
        "children": [_node(c) for c in node.children],
        **_sorted(node.extra),
    }


def dumps(doc: FormDocument) -> str:
    data = {
        "schema_version": doc.schema_version,
        "form": _node(doc.form),
        "metadata": _sorted(doc.metadata),
        **_sorted(doc.extra),
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


_MAX_LEVELS = 100  # what walks a form is recursive
_KINDS = {dict: "an object", list: "a list", str: "a text", int: "an integer"}


def _check(value: Any, kind: type, path: str) -> Any:
    if type(value) is not kind:
        raise FormError(
            f"Invalid form structure: {path or 'the document'}: "
            f"expected {_KINDS[kind]}, got {type(value).__name__}"
        )
    return value


def _fields(data: Any, path: str, required: dict[str, type], optional: dict[str, type]) -> dict:
    """The known fields of an object, with the others in `extra`."""
    known, inside = required | optional, f"{path}." if path else ""
    _check(data, dict, path)
    for name in required:
        if name not in data:
            raise FormError(f"Invalid form structure: {inside}{name}: missing")
    values = {k: _check(v, known[k], inside + k) for k, v in data.items() if k in known}
    return values | {"extra": {k: v for k, v in data.items() if k not in known}}


def _read_node(data: Any, path: str, level: int = 1) -> Node:
    if level > _MAX_LEVELS:
        raise RecursionError
    required = {"id": str, "type": str, "name": str}
    values = _fields(data, path, required, {"props": dict, "events": dict, "children": list})
    for event, method in values.get("events", {}).items():
        _check(method, str, f"{path}.events.{event}")
    children = enumerate(values.pop("children", []))
    nodes = [_read_node(child, f"{path}.children[{i}]", level + 1) for i, child in children]
    return Node(**values, children=nodes)


def loads(text: str) -> FormDocument:
    try:
        data = json.loads(text.removeprefix("\ufeff"))
        values = _fields(data, "", {"schema_version": int, "form": dict}, {"metadata": dict})
        return FormDocument(**values | {"form": _read_node(values["form"], "form")})
    except json.JSONDecodeError as exc:
        raise FormError(f"Invalid JSON: {exc}") from exc
    except RecursionError as exc:
        raise FormError("Invalid form structure: too many levels") from exc


def load_form(path: Path) -> tuple[FormDocument, list[Issue]]:
    """Read and validate a form. Raises FormError on errors; returns the warnings."""
    try:
        doc = loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        raise FormError(f"{path.name} is not UTF-8: {exc}") from exc
    warnings = []
    if doc.form.name != path.stem:
        message = f"Form name {doc.form.name!r} does not match the file; using {path.stem!r}"
        warnings.append(Issue("warning", "form.name", message))
        doc.form.name = path.stem
    issues = validate(doc, form_name=path.stem) + warnings
    if any(i.severity == "error" for i in issues):
        raise FormError(issues)
    return doc, issues


def save_form(doc: FormDocument, path: Path) -> None:
    path.write_text(dumps(doc), encoding="utf-8", newline="")
