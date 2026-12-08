"""Deterministic .pydeiform serialization (spec 4.3)."""

import json
from typing import Any

from pydantic import ValidationError

from .model import FormDocument, Node
from .registry import get_spec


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
    return prop is not None and type(value) is type(prop.default) and value == prop.default


def _extras(model: Node | FormDocument) -> dict[str, Any]:
    extra = model.model_extra or {}
    return {k: extra[k] for k in sorted(extra)}


def _node(node: Node) -> dict[str, Any]:
    return {
        "id": node.id,
        "type": node.type,
        "name": node.name,
        "props": {k: v for k, v in sorted(node.props.items()) if not _is_default(node.type, k, v)},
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
