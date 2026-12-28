"""Operations on a form document (spec 6.1). They mutate `doc` or raise OperationError."""

import re
import uuid
from collections.abc import Collection, Iterable, Iterator, Mapping
from copy import deepcopy

from pydei.core import (
    REGISTRY,
    ROOTS,
    SIDES,
    Color,
    ComponentSpec,
    FormDocument,
    Node,
    PropSpec,
    Shortcut,
    Spacing,
    can_contain,
    check_props,
    check_value,
    get_spec,
    is_valid_method_name,
    is_valid_name,
    node_props,
    shortcut_text,
    spacing_sides,
)

from .names import next_component_name, next_name

_CHILD_PROPS = {p.name for spec in REGISTRY.values() for p in spec.child_props}
_CASCADE = 20  # pixels between components that go to a Stack together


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


def _container(doc: FormDocument, node_id: str, index: int, types: Iterable[str]) -> Node:
    """The container `node_id`, if it can have components of these types at `index`."""
    parent = _node(doc, node_id)
    if not _spec(parent).is_container:
        raise OperationError(f"{parent.name} cannot contain components")
    if not 0 <= index <= len(parent.children):
        raise OperationError(f"Invalid position {index} in {parent.name}")
    for type_name in types:
        if not can_contain(parent.type, type_name):
            raise OperationError(f"{type_name} cannot be in a {parent.type}")
    return parent


def _insert(parent: Node, index: int, nodes: list[Node]) -> None:
    """The properties that only the old container gives are lost. A StatusBar is always last."""
    parent.children[index:index] = nodes
    parent.children.sort(key=lambda node: node.type == "StatusBar")
    for node in nodes:
        for name in _CHILD_PROPS - {p.name for p in node_props(node.type, parent.type)}:
            node.props.pop(name, None)


def home(doc: FormDocument, type_name: str) -> tuple[str, int]:
    """Where a new MenuBar, ToolBar or ContextMenu goes: at the start of the form, the MenuBar
    before the others. A StatusBar goes to the end."""
    children = doc.form.children
    if type_name == "StatusBar":
        return doc.form.id, len(children)
    top = ("MenuBar", "ToolBar", "ContextMenu")
    first = next((i for i, n in enumerate(children) if n.type not in top), len(children))
    return doc.form.id, 0 if type_name == "MenuBar" else first


def _only_one(doc: FormDocument, types: Iterable[str]) -> None:
    there = [n.type for n in doc.form.children]
    for type_name in types:
        if type_name in ("MenuBar", "StatusBar") and type_name in there:
            raise OperationError(f"The form already has a {type_name}")


def add_component(
    doc: FormDocument,
    type_name: str,
    parent_id: str,
    index: int,
    at: tuple[int, int] | None = None,
) -> Node:
    """`at`: left and top, in a Stack. A MenuBar, a StatusBar and a ContextMenu go to the
    form."""
    if get_spec(type_name) is None or type_name in ROOTS:
        raise OperationError(f"Cannot add a component of type {type_name!r}")
    if type_name in ("MenuBar", "StatusBar", "ContextMenu"):
        (parent_id, index), at = home(doc, type_name), None
    _only_one(doc, [type_name])
    parent = _container(doc, parent_id, index, [type_name])
    node = Node(id=str(uuid.uuid4()), type=type_name, name=next_component_name(doc, type_name))
    _insert(parent, index, [node])
    if at is not None:
        _set_place(node, *at)
    if type_name == "FormView":
        node.props["expand"] = True
    elif type_name == "Tab":
        node.props["label"] = f"Tab {node.name.removeprefix('tab')}"
    elif type_name in ("Menu", "MenuItem"):
        name = type_name.removeprefix("Menu") or "Menu"
        node.props["text"] = f"{name} {re.sub(r'[^0-9]', '', node.name)}"
    elif type_name == "TabView":
        for i in range(2):
            add_component(doc, "Tab", node.id, i)
    if type_name in ("MenuBar", "Menu", "ContextMenu"):
        add_component(doc, "Menu" if type_name == "MenuBar" else "MenuItem", node.id, 0)
    elif type_name == "StatusBar":
        add_component(doc, "Label", node.id, 0).props["value"] = "Ready"
    return node


def _set_place(node: Node, left: int, top: int) -> None:
    for side in SIDES:
        node.props.pop(side, None)
    node.props |= {"left": max(left, 0), "top": max(top, 0)}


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


def _keep_a_tab(doc: FormDocument, nodes: list[Node], target: Node | None = None) -> None:
    """A TabView without tabs cannot be drawn. `target`: where the nodes go."""
    going = {n.id for n in nodes}
    for parent, _ in (find_parent(doc, n.id) for n in nodes if n.type == "Tab"):
        if parent is not target and going.issuperset(child.id for child in parent.children):
            raise OperationError(f"{parent.name} must have a tab")


def _forget_menus(doc: FormDocument) -> None:
    """No component keeps the name of a ContextMenu that is not in the form."""
    menus = {n.name for n in doc.iter_nodes() if n.type == "ContextMenu"}
    for node in doc.iter_nodes():
        if node.props.get("context_menu", "") not in menus:
            node.props.pop("context_menu", None)


def _rename_menu(nodes: Iterable[Node], old: str, new: str) -> None:
    for node in nodes:
        if node.props.get("context_menu") == old:
            node.props["context_menu"] = new


def _take_out(doc: FormDocument, nodes: list[Node]) -> None:
    for node in nodes:
        parent, index = find_parent(doc, node.id)
        parent.children.pop(index)


def move_components(
    doc: FormDocument, node_ids: Collection[str], new_parent_id: str, index: int
) -> None:
    """Move to `index`, a slot position in the new parent's current child list."""
    nodes = _components(doc, node_ids)
    target = _node(doc, new_parent_id)
    for node in nodes:
        if any(n is target for n in _walk(node)):
            raise OperationError(f"Cannot move {node.name} into itself")
    _container(doc, new_parent_id, index, [n.type for n in nodes])
    _keep_a_tab(doc, nodes, target)
    moving = {n.id for n in nodes}
    index -= sum(child.id in moving for child in target.children[:index])
    _take_out(doc, nodes)
    _insert(target, index, nodes)


def place_components(
    doc: FormDocument,
    node_ids: Collection[str],
    dragged_id: str,
    stack_id: str,
    at: tuple[int, int],
) -> None:
    """Put the components in a Stack, with the corner of the dragged one at `at`. The ones that
    were already in it move by the same distance."""
    stack, dragged = _node(doc, stack_id), _node(doc, dragged_id)
    inside = [n for n in stack.children if n.id in node_ids]
    if dragged in inside:
        by = [at[i] - (dragged.props.get(side) or 0) for i, side in enumerate(SIDES[:2])]
        for node in inside:
            left, top = (node.props.get(side) or 0 for side in SIDES[:2])
            _set_place(node, left + by[0], top + by[1])
    new = [n for n in _components(doc, node_ids) if n not in inside]
    if new:
        move_components(doc, [n.id for n in new], stack_id, len(stack.children))
    for i, node in enumerate(new):
        _set_place(node, max(at[0], 0) + i * _CASCADE, max(at[1], 0) + i * _CASCADE)


def remove_components(doc: FormDocument, node_ids: Collection[str]) -> None:
    nodes = _components(doc, node_ids)
    _keep_a_tab(doc, nodes)
    _take_out(doc, nodes)
    _forget_menus(doc)


def paste_components(
    doc: FormDocument, nodes: list[Node], parent_id: str, index: int, keep_events: bool
) -> list[Node]:
    """Insert copies of `nodes`, which can be of another form. A name already used here gets
    another number."""
    _only_one(doc, [n.type for n in nodes])
    parent = _container(doc, parent_id, index, [n.type for n in nodes])
    copies = deepcopy(nodes)
    pasted = [n for copy in copies for n in _walk(copy)]
    here = {n.name for n in doc.iter_nodes()}
    used = here | {n.name for n in pasted}
    for node in pasted:
        node.id = str(uuid.uuid4())
        if node.name in here or not is_valid_name(node.name, doc.form.type):
            old, node.name = node.name, next_name(used, node.name.rstrip("0123456789"))
            used.add(node.name)
            if node.type == "ContextMenu":
                _rename_menu(pasted, old, node.name)
        if not keep_events:
            node.events = {}
    _insert(parent, index, copies)
    _forget_menus(doc)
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
    new.props |= {k: v for k, v in nodes[0].props.items() if k in _CHILD_PROPS}
    inner = new.children[0] if type_name == "TabView" else new
    move_components(doc, node_ids, inner.id, 0)
    return new


def _parse(prop: PropSpec, text: str) -> object:
    """The value of a text typed in the Inspector. Empty is automatic, when there is one."""
    text = text.strip()
    if not text and prop.default is None:
        return None
    if prop.type is Color:
        return text
    if prop.type is Shortcut:
        *held, key = (part.strip().lower() for part in text.split("+"))
        known = {name: name in held for name in ("ctrl", "alt", "shift")}
        return text if set(held) - set(known) else shortcut_text(key, **known)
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


def parse_options(text: str, commas: bool = True) -> list[str]:
    """One option in each line that is not empty. `commas`: a single line can have them all, with
    commas, as one option alone is no choice."""
    lines = [line for line in text.splitlines() if line.strip()]
    if commas and len(lines) == 1:
        lines = lines[0].split(",")
    return [line.strip() for line in lines if line.strip()]


def set_prop(doc: FormDocument, node_id: str, name: str, value: object) -> None:
    set_props(doc, name, {node_id: value})


def set_props(doc: FormDocument, name: str, values: dict[str, object]) -> None:
    """Set a property of several components, by id: all of them, or none if a value is invalid."""
    checked = []
    for node_id, value in values.items():
        node = _node(doc, node_id)
        found = find_parent(doc, node_id)
        props = node_props(_spec(node).type, found[0].type if found else None)
        prop = next((p for p in props if p.name == name), None)
        if prop is None:
            raise OperationError(f"{node.type} has no property {name!r}")
        if isinstance(value, str) and prop.type in (int, float, Color, Spacing, Shortcut):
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
        limits = ("options", "min_date", "max_date", "min_value", "max_value")
        if name in limits and check_props(node.type, node.props):
            node.props.pop("value")  # it was one of the old options, or is out of the new limits


def resize(doc: FormDocument, node_id: str, size: dict[str, int]) -> None:
    """Set the width, the height or both, as one change."""
    for name, value in size.items():
        set_prop(doc, node_id, name, value)


def check_component_name(doc: FormDocument, node_id: str, new_name: str) -> None:
    """OperationError if the component cannot have this name."""
    node = _node(doc, node_id)
    if node is doc.form:
        raise OperationError("The form is named after its file and cannot be renamed here")
    if not is_valid_name(new_name, doc.form.type):
        raise OperationError(f"Invalid name {new_name!r}")
    if any(n.name == new_name and n is not node for n in doc.iter_nodes()):
        raise OperationError(f"Name {new_name!r} is already used")


def rename_component(
    doc: FormDocument, node_id: str, new_name: str, methods: Mapping[str, str] | None = None
) -> None:
    """`methods`: the ones renamed with it, in all the events that use them."""
    check_component_name(doc, node_id, new_name)
    node = _node(doc, node_id)
    if node.type == "ContextMenu":
        _rename_menu(doc.iter_nodes(), node.name, new_name)
    node.name = new_name
    for old, new in (methods or {}).items():
        rename_method(doc, old, new)


def rename_method(doc: FormDocument, old: str, new: str) -> None:
    if not is_valid_method_name(new):
        raise OperationError(f"Invalid method name {new!r}")
    for node in doc.iter_nodes():
        node.events = {e: new if m == old else m for e, m in node.events.items()}


def rename_shown_form(doc: FormDocument, old: str, new: str) -> bool:
    """The FormViews that show the form `old` show `new`. False: there are none."""
    views = [n for n in doc.iter_nodes() if n.type == "FormView" and n.props.get("form") == old]
    for node in views:
        node.props["form"] = new
    return bool(views)


def shortcut_owner(doc: FormDocument, node_id: str) -> Node | None:
    """The first of the other components with the shortcut of this one."""
    shortcut = _node(doc, node_id).props.get("shortcut")
    others = (n for n in doc.iter_nodes() if n.id != node_id)
    return next((n for n in others if shortcut and n.props.get("shortcut") == shortcut), None)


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


def open_tab(tab_view: Node, shown: Mapping[str, str]) -> Node | None:
    """The tab the designer shows: the one in `shown`, by TabView, or the one of the app."""
    tabs = tab_view.children
    index = min(tab_view.props.get("selected_index", 0), len(tabs) - 1)
    first = tabs[index] if tabs else None
    return next((tab for tab in tabs if tab.id == shown.get(tab_view.id)), first)


def slot_towards(
    doc: FormDocument,
    node_ids: Collection[str],
    direction: str,
    shown: Mapping[str, str] | None = None,
) -> tuple[str, int] | None:
    """Where `move_components` puts the components to go one place "up" or "down" in their
    container, out of it ("left") or into the one next to them ("right"). None: nowhere.
    `shown`: as in `open_tab`."""
    parent = common_parent(doc, node_ids)
    if parent is None:
        return None
    nodes = top_nodes(doc, node_ids)
    places = [find_parent(doc, n.id)[1] for n in nodes]
    before, after = places[0] - 1, places[-1] + 1
    if direction == "up":
        return (parent.id, before) if before >= 0 else None
    if direction == "down":
        return (parent.id, after + 1) if after < len(parent.children) else None
    if direction == "left":
        while outer := find_parent(doc, parent.id):
            parent, index = outer
            if can_contain(parent.type, nodes[0].type):
                return parent.id, index + 1
        return None
    for i in (before, after):
        if 0 <= i < len(parent.children):
            target = parent.children[i]
            if target.type == "TabView":
                target = open_tab(target, shown or {})
            spec = get_spec(target.type) if target else None
            if spec and spec.is_container and can_contain(target.type, nodes[0].type):
                return target.id, len(target.children)
    return None
