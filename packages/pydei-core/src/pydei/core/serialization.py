"""Deterministic .pydeiform serialization (spec 4.3)."""

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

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


def _extras(model: Node | FormDocument) -> dict[str, Any]:
    extra = model.model_extra or {}
    return {k: extra[k] for k in sorted(extra)}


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
        "events": {k: node.events[k] for k in sorted(node.events)},
        "children": [_node(c) for c in node.children],
        **_extras(node),
    }


def dumps(doc: FormDocument) -> str:
    data = {
        "schema_version": doc.schema_version,
        "form": _node(doc.form),
        "metadata": {k: doc.metadata[k] for k in sorted(doc.metadata)},
        **_extras(doc),
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def loads(text: str) -> FormDocument:
    try:
        return FormDocument.model_validate(json.loads(text.removeprefix("﻿")))
    except json.JSONDecodeError as exc:
        raise FormError(f"Invalid JSON: {exc}") from exc
    except ValidationError as exc:
        raise FormError(f"Invalid form structure: {exc}") from exc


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
