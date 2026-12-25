"""Operations on a form document (spec 6.1). They mutate `doc` or raise OperationError."""

import re
import uuid

from pydei.core import (
    SIDES,
    Color,
    ComponentSpec,
    FormDocument,
    Node,
    PropSpec,
    Spacing,
    check_value,
    get_spec,
    is_valid_method_name,
    is_valid_name,
    spacing_sides,
)

from .names import next_component_name


class OperationError(ValueError):
    pass


def find_node(doc: FormDocument, node_id: str) -> Node | None:
    return next((n for n in doc.iter_nodes() if n.id == node_id), None)


def find_parent(doc: FormDocument, node_id: str) -> tuple[Node, int] | None:
    for parent in doc.iter_nodes():
        for i, child in enumerate(parent.children):
            if child.id == node_id:
                return parent, i
    return None


def _node(doc: FormDocument, node_id: str) -> Node:
    node = find_node(doc, node_id)
    if node is None:
        raise OperationError(f"Component {node_id} not found")
    return node


def _spec(node: Node) -> ComponentSpec:
    spec = get_spec(node.type)
    if spec is None:
        raise OperationError(f"Unknown component type {node.type!r}")
    return spec


def _container(doc: FormDocument, node_id: str, index: int, size: int) -> Node:
    parent = _node(doc, node_id)
    if not _spec(parent).is_container:
        raise OperationError(f"{parent.name} cannot contain components")
    if not 0 <= index <= size:
        raise OperationError(f"Invalid position {index} in {parent.name}")
    return parent


def add_component(doc: FormDocument, type_name: str, parent_id: str, index: int) -> Node:
    if get_spec(type_name) is None or type_name == "Form":
        raise OperationError(f"Cannot add a component of type {type_name!r}")
    parent = _node(doc, parent_id)
    _container(doc, parent_id, index, len(parent.children))
    node = Node(id=str(uuid.uuid4()), type=type_name, name=next_component_name(doc, type_name))
    parent.children.insert(index, node)
    return node


def move_component(doc: FormDocument, node_id: str, new_parent_id: str, index: int) -> None:
    """Move to `index`, a slot position in the new parent's current child list."""
    node = _node(doc, node_id)
    if node is doc.form:
        raise OperationError("The form cannot be moved")
    target = _node(doc, new_parent_id)
    if any(n.id == new_parent_id for n in FormDocument(schema_version=1, form=node).iter_nodes()):
        raise OperationError(f"Cannot move {node.name} into itself")
    _container(doc, new_parent_id, index, len(target.children))
    old_parent, old_index = find_parent(doc, node_id)
    old_parent.children.pop(old_index)
    if old_parent is target and old_index < index:
        index -= 1
    target.children.insert(index, node)


def remove_component(doc: FormDocument, node_id: str) -> None:
    node = _node(doc, node_id)
    if node is doc.form:
        raise OperationError("The form cannot be removed")
    parent, index = find_parent(doc, node_id)
    parent.children.pop(index)


def _parse(prop: PropSpec, text: str) -> object:
    """The value of a text typed in the Inspector. Empty is automatic, when there is one."""
    text = text.strip()
    if not text and prop.default is None:
        return None
    if prop.type is Color:
        return text
    if prop.type is Spacing:
        side = rf"({'|'.join(SIDES)})\s*[:=]?\s*(\d+)"
        if text.isdecimal():
            return int(text)
        if re.fullmatch(rf"{side}(\s*[,;]?\s*{side})*", text, re.I):
            return {name.lower(): int(size) for name, size in re.findall(side, text, re.I)}
        raise OperationError(f"{prop.name}: write a number, or sides such as: left 8, top 4")
    try:
        return prop.type(text)
    except ValueError:
        raise OperationError(f"{prop.name}: {text!r} is not a valid {prop.type.__name__}") from None


def prop_text(value: object) -> str:
    """A property value as `set_prop` reads it."""
    if value is None:
        return ""
    if isinstance(value, dict):
        return ", ".join(f"{side} {size}" for side, size in value.items())
    return str(value)


def set_side(value: int | dict[str, int] | None, side: str, text: str) -> int | dict[str, int]:
    """The spacing `value` with a new size for one side, in its shortest form."""
    text = text.strip() or "0"
    if not text.isdecimal():
        raise OperationError(f"{side}: use a whole number")
    sides = dict(zip(SIDES, spacing_sides(value or 0), strict=True)) | {side: int(text)}
    if len(set(sides.values())) == 1:
        return sides[side]
    return {name: size for name, size in sides.items() if size}


def set_prop(doc: FormDocument, node_id: str, name: str, value: object) -> None:
    node = _node(doc, node_id)
    prop = _spec(node).prop(name)
    if prop is None:
        raise OperationError(f"{node.type} has no property {name!r}")
    if isinstance(value, str) and prop.type in (int, float, Color, Spacing):
        value = _parse(prop, value)
    if message := check_value(prop, value):
        raise OperationError(f"{name}: {message}")
    if value == prop.default:
        node.props.pop(name, None)
    else:
        node.props[name] = value


def rename_component(doc: FormDocument, node_id: str, new_name: str) -> None:
    node = _node(doc, node_id)
    if node is doc.form:
        raise OperationError("The form is named after its file and cannot be renamed here")
    if not is_valid_name(new_name):
        raise OperationError(f"Invalid name {new_name!r}")
    if any(n.name == new_name and n is not node for n in doc.iter_nodes()):
        raise OperationError(f"Name {new_name!r} is already used")
    node.name = new_name


def set_event(doc: FormDocument, node_id: str, event: str, method_name: str) -> None:
    node = _node(doc, node_id)
    if event not in _spec(node).events:
        raise OperationError(f"{node.type} has no event {event!r}")
    if not method_name:
        node.events.pop(event, None)
    elif not is_valid_method_name(method_name):
        raise OperationError(f"Invalid method name {method_name!r}")
    else:
        node.events[event] = method_name
