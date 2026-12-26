"""Operations on a form document (spec 6.1). They mutate `doc` or raise OperationError."""

import re
import uuid
from collections.abc import Collection, Iterator

from pydei.core import (
    SIDES,
    Color,
    ComponentSpec,
    FormDocument,
    Node,
    PropSpec,
    Spacing,
    check_props,
    check_value,
    get_spec,
    is_valid_method_name,
    is_valid_name,
    spacing_sides,
)

from .names import next_component_name, next_name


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


def _walk(node: Node) -> Iterator[Node]:
    return FormDocument(schema_version=1, form=node).iter_nodes()


def top_nodes(doc: FormDocument, node_ids: Collection[str]) -> list[Node]:
    """The components in tree order, without the form and the ones inside another of them."""
    inside: set[str] = set()
    found = []
    for node in doc.iter_nodes():
        if node.id in node_ids and node is not doc.form and node.id not in inside:
            found.append(node)
            inside |= {n.id for n in _walk(node)}
    return found


def _components(doc: FormDocument, node_ids: Collection[str]) -> list[Node]:
    nodes = top_nodes(doc, node_ids)
    if not nodes:
        raise OperationError("Select a component other than the form")
    return nodes


def move_components(
    doc: FormDocument, node_ids: Collection[str], new_parent_id: str, index: int
) -> None:
    """Move to `index`, a slot position in the new parent's current child list."""
    nodes = _components(doc, node_ids)
    target = _node(doc, new_parent_id)
    for node in nodes:
        if any(n is target for n in _walk(node)):
            raise OperationError(f"Cannot move {node.name} into itself")
    _container(doc, new_parent_id, index, len(target.children))
    moving = {n.id for n in nodes}
    index -= sum(child.id in moving for child in target.children[:index])
    remove_components(doc, moving)
    target.children[index:index] = nodes


def remove_components(doc: FormDocument, node_ids: Collection[str]) -> None:
    for node in _components(doc, node_ids):
        parent, index = find_parent(doc, node.id)
        parent.children.pop(index)


def paste_components(
    doc: FormDocument, nodes: list[Node], parent_id: str, index: int, keep_events: bool
) -> list[Node]:
    """Insert copies of `nodes`, which can be of another form. A name already used here gets
    another number."""
    parent = _node(doc, parent_id)
    _container(doc, parent_id, index, len(parent.children))
    copies = [node.model_copy(deep=True) for node in nodes]
    pasted = [n for copy in copies for n in _walk(copy)]
    here = {n.name for n in doc.iter_nodes()}
    used = here | {n.name for n in pasted}
    for node in pasted:
        node.id = str(uuid.uuid4())
        if node.name in here:
            node.name = next_name(used, node.name.rstrip("0123456789"))
            used.add(node.name)
        if not keep_events:
            node.events = {}
    parent.children[index:index] = copies
    return copies


def common_parent(doc: FormDocument, node_ids: Collection[str]) -> Node | None:
    """The container of all the components, or None if there is not only one."""
    parents = {p.id: p for n in top_nodes(doc, node_ids) for p, _ in [find_parent(doc, n.id)]}
    return next(iter(parents.values())) if len(parents) == 1 else None


def wrap_components(doc: FormDocument, node_ids: Collection[str], type_name: str) -> Node:
    """Put the components in a new container, in the place of the first one."""
    nodes = _components(doc, node_ids)
    parent = common_parent(doc, node_ids)
    if parent is None:
        raise OperationError("The components are not in the same container")
    spec = get_spec(type_name)
    if spec is None or not spec.is_container:
        raise OperationError(f"{type_name} cannot contain components")
    new = add_component(doc, type_name, parent.id, find_parent(doc, nodes[0].id)[1])
    move_components(doc, node_ids, new.id, 0)
    return new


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


def parse_options(text: str) -> list[str]:
    """One option in each line that is not empty."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def set_prop(doc: FormDocument, node_id: str, name: str, value: object) -> None:
    set_props(doc, name, {node_id: value})


def set_props(doc: FormDocument, name: str, values: dict[str, object]) -> None:
    """Set a property of several components, by id: all of them, or none if a value is invalid."""
    checked = []
    for node_id, value in values.items():
        node = _node(doc, node_id)
        prop = _spec(node).prop(name)
        if prop is None:
            raise OperationError(f"{node.type} has no property {name!r}")
        if isinstance(value, str) and prop.type in (int, float, Color, Spacing):
            value = _parse(prop, value)
        if value == "" and prop.default is None:
            value = None
        if isinstance(value, tuple):  # as in the registry
            value = list(value)
        message = check_value(prop, value)
        if not message and name == "value":
            message = check_props(node.type, node.props | {name: value})
        if message:
            raise OperationError(f"{name}: {message}")
        checked.append((node, prop, value))
    for node, prop, value in checked:
        if value == prop.default or value == []:
            node.props.pop(name, None)
        else:
            node.props[name] = value
        if name == "options" and check_props(node.type, node.props):
            node.props.pop("value")  # it was one of the old options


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


def slot_towards(
    doc: FormDocument, node_ids: Collection[str], direction: str
) -> tuple[str, int] | None:
    """Where `move_components` puts the components to go one place "up" or "down" in their
    container, out of it ("left") or into the one next to them ("right"). None: nowhere."""
    parent = common_parent(doc, node_ids)
    if parent is None:
        return None
    places = [find_parent(doc, n.id)[1] for n in top_nodes(doc, node_ids)]
    before, after = places[0] - 1, places[-1] + 1
    if direction == "up":
        return (parent.id, before) if before >= 0 else None
    if direction == "down":
        return (parent.id, after + 1) if after < len(parent.children) else None
    if direction == "left":
        outer = find_parent(doc, parent.id)
        return (outer[0].id, outer[1] + 1) if outer else None
    for i in (before, after):
        if 0 <= i < len(parent.children):
            spec = get_spec(parent.children[i].type)
            if spec is not None and spec.is_container:
                return parent.children[i].id, len(parent.children[i].children)
    return None
