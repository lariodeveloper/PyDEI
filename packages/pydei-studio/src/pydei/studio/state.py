"""State of the Studio: the open project and form. No Flet here, so it is testable."""

from collections.abc import Callable, Collection
from copy import deepcopy
from pathlib import Path
from time import monotonic
from typing import NamedTuple

from pydei.core import (
    FormDocument,
    Issue,
    Node,
    can_contain,
    dumps,
    get_spec,
    load_form,
    loads,
    save_form,
)
from pydei.designer import (
    FileOpError,
    PartialDelete,
    Project,
    create_form,
    delete,
    form_files,
    libraries_in,
    move,
    ops,
    rename,
    write_ui_module,
)

from .strings import TEXT

_MAX_STEPS = 100
_JOIN_SECONDS = 1.0  # quick changes of a number (the - and + buttons) are one step


class _Step(NamedTuple):
    text: str  # the form, as in the file
    selected: list[str]
    names: dict[str, str] = {}  # old and new, when the change renamed something in the code


_ITEMS = ("MenuItem", "Menu", "Separator")
_PARTS = {
    "TabView": ("Tab",),
    "MenuBar": ("Menu",),
    "Menu": _ITEMS,
    "ContextMenu": _ITEMS,
    "ToolBar": ("Button", "Separator"),
    "StatusBar": ("Label", "ProgressBar", "Separator"),
}


def _methods(doc: FormDocument) -> set[str]:
    return {method for node in doc.iter_nodes() for method in node.events.values()}


class StudioState:
    def __init__(self, project: Project) -> None:
        self.project = project
        self.form_path: Path | None = None
        self.doc: FormDocument | None = None
        self.selected: list[str] = []  # component ids; the form is only selected alone
        self._range_start: str | None = None  # where a Shift+click begins
        self.cursor: str | None = None  # the arrows go on from here
        self.collapsed: set[str] = set()  # containers closed in the tree
        self.shown_tabs: dict[str, str] = {}  # the tab on screen of each TabView
        self._copied: list[Node] = []
        self._copied_from: Path | None = None
        self._copies: set[str] = set()  # what was copied, and what it was pasted as
        self.dirty = False
        self.revision = 0  # changes when an undo replaces the document
        self._saved: str | None = None  # the text of the saved form
        self._undo: list[_Step] = []
        self._redo: list[_Step] = []
        self._last_number: tuple[object, float] = (None, 0.0)  # which property, and when
        self.typing = False  # a text field has focus: keys edit text, not the form
        self.on_saved: Callable[[Path], None] = lambda path: None  # a form that changed on disk
        self.on_error: Callable[[str], None] = lambda text: None  # a change that cannot be made
        self.listeners: list[Callable[[], None]] = []

    def _notify(self) -> None:
        self._reveal()
        for listener in list(self.listeners):
            listener()

    def open_form(self, path: Path) -> list[Issue]:
        """Open a form; raises FormError if it cannot be read. Returns the warnings."""
        doc, warnings = load_form(path)
        self.form_path, self.doc = path, doc
        self.selected = []
        self._forget_history()
        self._notify()
        return warnings

    def close_form(self) -> None:
        self.form_path = self.doc = None
        self.selected = []
        self._forget_history()
        self._notify()

    def _forget_history(self) -> None:
        self._undo, self._redo = [], []
        self._last_number = (None, 0.0)
        self._saved = dumps(self.doc) if self.doc else None
        self.dirty = False

    def _holds_form(self, path: Path) -> bool:
        return self.form_path is not None and self.form_path.is_relative_to(path)

    def would_lose_changes(self, paths: list[Path]) -> bool:
        """True when removing `paths` discards unsaved changes of the open form."""
        return self.dirty and any(self._holds_form(p) for p in paths)

    def rename_path(self, path: Path, new_name: str) -> Path:
        """Rename a project file or folder; the open form follows a renamed folder."""
        moves_form = self._holds_form(path)
        if moves_form and self.dirty:
            raise FileOpError("Save the form first")
        new = rename(self.project, path, new_name)
        if moves_form:
            self.form_path = new / self.form_path.relative_to(path)
            self._notify()
        return new

    def move_path(self, path: Path, folder: Path) -> list[tuple[Path, Path]]:
        """Move a project file, form or folder; the open form follows."""
        moves_form = self._holds_form(path) or self.form_path in form_files(path)
        if moves_form and self.dirty:
            raise FileOpError("Save the form first")
        moved = move(self.project, path, folder)
        if moves_form:
            old, new = next(m for m in moved if self._holds_form(m[0]))
            self.form_path = new / self.form_path.relative_to(old)
            self._notify()
        return moved

    def form_moved(self, path: Path) -> None:
        """The open form has another name. The undo steps have the old one, so they go."""
        if self._copied_from == self.form_path:
            self._copied_from = path
        self.open_form(path)
        self.select(self.doc.form.id)
        self.on_saved(path)

    def delete_path(self, path: Path, trash: Callable[[str], None] | None = None) -> list[Path]:
        """Move a project file or folder to the Recycle Bin; closes the open form if removed."""
        try:
            deleted = delete(self.project, path, *([trash] if trash else []))
        except PartialDelete as exc:
            if any(self._holds_form(p) for p in exc.deleted):
                self.close_form()  # saving it would bring the files back
            raise
        if any(self._holds_form(p) for p in deleted):
            self.close_form()
        return deleted

    def save(self) -> None:
        before = self.form_path.read_bytes() if self.form_path.exists() else None
        save_form(self.doc, self.form_path)
        write_ui_module(self.form_path, self.doc)
        self._saved = dumps(self.doc)
        self.dirty = False
        self._notify()
        if self.form_path.read_bytes() != before:
            self.on_saved(self.form_path)

    def new_form(self, name: str, type_name: str = "Form") -> Path:
        path = create_form(self.project.root / "src" / "forms", name, type_name)
        self.open_form(path)
        return path

    def apply(self, op: Callable[..., object], *args: object) -> object:
        """Run an operation from `pydei.designer.ops` on the open document."""
        before = _Step(dumps(self.doc), self.selected)
        result = op(self.doc, *args)
        text = dumps(self.doc)
        if text != before.text:
            if not self._continues(op, args):
                self._undo = [*self._undo, before][-_MAX_STEPS:]
            self._redo = []
            self.dirty = text != self._saved
        self._notify()
        return result

    def attempt(self, op: Callable[..., object], *args: object) -> object:
        """`apply`, but a change that cannot be made is shown to the user. Returns None then."""
        try:
            return self.apply(op, *args)
        except ops.OperationError as exc:
            self.on_error(str(exc))
            return None

    def _continues(self, op: Callable[..., object], args: tuple[object, ...]) -> bool:
        """Whether a change of a number goes on with the last step."""
        is_number = op is ops.set_props and all(type(v) is int for v in args[1].values())
        key = (args[0], *args[1]) if is_number else None
        last, self._last_number = self._last_number, (key, monotonic())
        return is_number and last[0] == key and self._last_number[1] - last[1] < _JOIN_SECONDS

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def methods(self) -> set[str]:
        """The methods the events of the form use."""
        return _methods(self.doc)

    def note_rename(self, names: dict[str, str]) -> None:
        """The last change was this rename: undoing it takes the code back too."""
        self._undo[-1] = self._undo[-1]._replace(names=names)

    @property
    def undo_names(self) -> dict[str, str]:
        """What undo renames, from the name of now."""
        return {new: old for old, new in self._undo[-1].names.items()} if self._undo else {}

    @property
    def redo_names(self) -> dict[str, str]:
        return self._redo[-1].names if self._redo else {}

    def undo(self) -> list[str]:
        """Undo the last change. Returns the methods that stay in the code without an event."""
        if not self._undo:
            return []
        methods = _methods(self.doc)
        self._go(self._undo, self._redo)
        return sorted(methods - _methods(self.doc))

    def redo(self) -> None:
        if self._redo:
            self._go(self._redo, self._undo)

    def _go(self, source: list[_Step], other: list[_Step]) -> None:
        step = source.pop()
        other.append(_Step(dumps(self.doc), self.selected, step.names))
        self.doc, self.selected = loads(step.text), step.selected
        self._range_start = self.cursor = self.selected_id
        self.dirty = step.text != self._saved
        self._last_number = (None, 0.0)
        self.revision += 1
        self._notify()

    @property
    def selected_id(self) -> str | None:
        """The last one selected."""
        return self.selected[-1] if self.selected else None

    def select(self, node_id: str | None) -> None:
        self._range_start = self.cursor = node_id
        self._select([node_id] if node_id else [])

    def _select(self, node_ids: list[str]) -> None:
        self.selected = node_ids
        self._notify()

    def toggle(self, node_id: str) -> None:
        """Ctrl+click: add the component to the selection, or take it out."""
        form_id = self.doc.form.id
        if form_id in (node_id, *self.selected):
            self.select(node_id)
            return
        self._range_start = self.cursor = node_id
        others = [i for i in self.selected if i != node_id]
        self._select(others if node_id in self.selected else [*others, node_id])

    def select_to(self, node_id: str) -> None:
        """Shift+click in the tree: select from the last clicked component to this one."""
        order = [n.id for n in self.visible()]
        if self._range_start not in order:
            self.select(node_id)
            return
        self.cursor = node_id
        first, last = sorted((order.index(self._range_start), order.index(node_id)))
        self._select(order[max(first, 1) : last + 1] or [node_id])  # 0 is the form

    def visible(self) -> list[Node]:
        """The lines of the tree: every component but the ones in a closed container."""
        hidden: set[str] = set()
        found = []
        for node in self.doc.iter_nodes() if self.doc else ():
            if node.id not in hidden:
                found.append(node)
            if node.id in hidden or node.id in self.collapsed:
                hidden |= {child.id for child in node.children}
        return found

    def toggle_collapsed(self, node_id: str) -> None:
        """Open or close a container in the tree. One that closes takes the selection of what
        is in it."""
        if node_id not in self.collapsed:
            self.collapsed.add(node_id)
            shown = {n.id for n in self.visible()}
            if not shown.issuperset(self.selected):
                self.select(node_id)
        else:
            self.collapsed.discard(node_id)
        self._notify()

    def _reveal(self) -> None:
        """Open the containers and show the tabs around the selected components."""
        for node_id in self.selected if self.doc else ():
            while parent := ops.find_parent(self.doc, node_id):
                if parent[0].type == "TabView":
                    self.shown_tabs[parent[0].id] = node_id
                node_id = parent[0].id
                self.collapsed.discard(node_id)

    def navigate(self, key: str, extend: bool) -> None:
        """An arrow, "home" or "end" pressed in the tree. `extend`: with Shift."""
        lines = self.visible()
        order = [n.id for n in lines]
        if not order:
            return
        if not self.selected or self.cursor not in order:
            self.select(self.cursor if self.cursor in order else order[0])
            return
        at = order.index(self.cursor)
        node, last = lines[at], len(order) - 1
        if key in ("left", "right"):
            opened = bool(node.children) and node.id not in self.collapsed
            closes = key == "left" and opened and node is not self.doc.form
            if closes or (key == "right" and node.children and not opened):
                self.toggle_collapsed(node.id)
                return
            parent = ops.find_parent(self.doc, node.id)
            target = node.children[0] if key == "right" and opened else node
            if key == "left" and parent:
                target = parent[0]
            self.select(target.id)
            return
        target = order[{"home": 0, "end": last, "up": max(at - 1, 0)}.get(key, min(at + 1, last))]
        if extend:
            self.select_to(target)
        else:
            self.select(target)

    def move(self, direction: str) -> None:
        """Move the selection "up", "down", "left" (out of its container) or "right" (into the
        one next to it)."""
        if self.doc is None:
            return
        if place := ops.slot_towards(self.doc, self.selected, direction, self.shown_tabs):
            self.attempt(ops.move_components, self.selected, *place)

    def _chosen(self) -> list[Node]:
        return ops.top_nodes(self.doc, self.selected) if self.doc else []

    def delete_selected(self) -> None:
        """Remove the selected components."""
        if nodes := self._chosen():
            parent, index = ops.find_parent(self.doc, nodes[-1].id)
            after = parent.children[index + 1 : index + 2] or [parent]
            before = len(parent.children)
            self.attempt(ops.remove_components, self.selected)
            if len(parent.children) == before:  # the last tab
                return
            self.select(None)
            self.cursor = after[0].id  # the arrows go on from there

    def copy(self) -> None:
        if nodes := self._chosen():
            self._copied = deepcopy(nodes)
            self._copied_from = self.form_path
            self._copies = {n.id for n in nodes}

    def cut(self) -> None:
        self.copy()
        self.delete_selected()

    @property
    def can_paste(self) -> bool:
        return self.doc is not None and bool(self._copied)

    def paste(self) -> None:
        """Paste into the selected container, or after the selected component."""
        if not self.can_paste:
            return
        place = self._place(self._copied[0].type, self._copies)
        if self._paste(self._copied, place, self._copied_from == self.form_path):
            self._copies.update(self.selected)

    def duplicate(self) -> None:
        if nodes := self._chosen():
            self._paste(nodes, self._after(nodes[-1]), True)

    def add(self, type_name: str) -> None:
        """Add a component from the palette, where a paste would put it."""
        if self.doc is None:
            return
        place = self._place(type_name)
        if type_name in ("MenuBar", "ToolBar", "StatusBar", "ContextMenu"):
            place = ops.home(self.doc, type_name)
        if node := self.attempt(ops.add_component, type_name, *place):
            self.select(node.id)
            if type_name == "Chart" and "charts" not in libraries_in(self.project.root):
                self.on_error(TEXT["chart_needs_library"])

    @property
    def can_add(self) -> tuple[str, ...]:
        """What the palette does not have, and goes in the selected component or after it."""
        chosen = self._chosen()
        if len(chosen) != 1:
            return ()
        parent = ops.find_parent(self.doc, chosen[0].id)[0]
        for kind in (chosen[0].type, parent.type):
            if kind in _PARTS:
                return _PARTS[kind]
        return ()

    def _place(self, type_name: str, closed: Collection[str] = ()) -> tuple[str, int]:
        """The end of the selected container, unless it is one of `closed`, or after the
        selected component. A TabView has only tabs, so the rest goes to the one on screen."""
        chosen = self._chosen()
        target = chosen[-1] if chosen else self.doc.form
        if target.type == "TabView" and type_name != "Tab" and target.id not in closed:
            target = ops.open_tab(target, self.shown_tabs) or target
        spec = get_spec(target.type)
        takes = spec is not None and spec.is_container and can_contain(target.type, type_name)
        if takes and target.id not in closed:
            return target.id, len(target.children)
        while found := ops.find_parent(self.doc, target.id):
            target, index = found
            if can_contain(target.type, type_name):
                return target.id, index + 1
        return target.id, len(target.children)  # nowhere: the operation says why

    def _after(self, node: Node) -> tuple[str, int]:
        parent, index = ops.find_parent(self.doc, node.id)
        return parent.id, index + 1

    def _paste(self, nodes: list[Node], place: tuple[str, int], keep_events: bool) -> bool:
        copies = self.attempt(ops.paste_components, nodes, *place, keep_events)
        if copies is None:
            return False
        self._range_start = self.cursor = copies[-1].id
        self._select([n.id for n in copies])
        return True

    @property
    def can_wrap(self) -> bool:
        parent = ops.common_parent(self.doc, self.selected) if self.doc else None
        if parent is None:
            return False
        nodes = [node for node in parent.children if node.id in self.selected]
        return all(can_contain("Column", node.type) for node in nodes)

    def wrap(self, type_name: str) -> None:
        """Put the selected components in a new container."""
        self.select(self.apply(ops.wrap_components, self.selected, type_name).id)

    def bind_event(self, node_id: str, event: str, method_name: str) -> None:
        """Bind the event to the method and save the form; nothing when already bound so."""
        node = ops.find_node(self.doc, node_id)
        if node.events.get(event) != method_name:
            self.apply(ops.set_event, node_id, event, method_name)
            self.save()
