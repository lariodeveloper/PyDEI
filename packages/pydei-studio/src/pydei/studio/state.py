"""State of the Studio: the open project and form. No Flet here, so it is testable."""

from collections.abc import Callable
from pathlib import Path
from time import monotonic
from typing import NamedTuple

from pydei.core import FormDocument, Issue, dumps, load_form, loads, save_form
from pydei.designer import (
    FileOpError,
    Project,
    create_form,
    delete,
    ops,
    rename,
    write_ui_module,
)

_MAX_STEPS = 100
_JOIN_SECONDS = 1.0  # quick changes of a number (the - and + buttons) are one step


class _Step(NamedTuple):
    text: str  # the form, as in the file
    selected_id: str | None


def _methods(doc: FormDocument) -> set[str]:
    return {method for node in doc.iter_nodes() for method in node.events.values()}


class StudioState:
    def __init__(self, project: Project) -> None:
        self.project = project
        self.form_path: Path | None = None
        self.doc: FormDocument | None = None
        self.selected_id: str | None = None
        self.dirty = False
        self.revision = 0  # changes when an undo replaces the document
        self._saved: str | None = None  # the text of the saved form
        self._undo: list[_Step] = []
        self._redo: list[_Step] = []
        self._last_number: tuple[object, float] = (None, 0.0)  # which property, and when
        self.typing = False  # a text field has focus: keys edit text, not the form
        self.on_saved: Callable[[Path], None] = lambda path: None  # a form that changed on disk
        self.listeners: list[Callable[[], None]] = []

    def _notify(self) -> None:
        for listener in list(self.listeners):
            listener()

    def open_form(self, path: Path) -> list[Issue]:
        """Open a form; raises FormError if it cannot be read. Returns the warnings."""
        doc, warnings = load_form(path)
        self.form_path, self.doc = path, doc
        self.selected_id = None
        self._forget_history()
        self._notify()
        return warnings

    def close_form(self) -> None:
        self.form_path = self.doc = self.selected_id = None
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

    def delete_path(self, path: Path, trash: Callable[[str], None] | None = None) -> list[Path]:
        """Move a project file or folder to the Recycle Bin; closes the open form if removed."""
        deleted = delete(self.project, path) if trash is None else delete(self.project, path, trash)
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

    def new_form(self, name: str) -> Path:
        path = create_form(self.project.root / "src" / "forms", name)
        self.open_form(path)
        return path

    def apply(self, op: Callable[..., object], *args: object) -> object:
        """Run an operation from `pydei.designer.ops` on the open document."""
        before = _Step(dumps(self.doc), self.selected_id)
        result = op(self.doc, *args)
        text = dumps(self.doc)
        if text != before.text:
            if not self._continues(op, args):
                self._undo = [*self._undo, before][-_MAX_STEPS:]
            self._redo = []
            self.dirty = text != self._saved
        self._notify()
        return result

    def _continues(self, op: Callable[..., object], args: tuple[object, ...]) -> bool:
        """Whether a change of a number goes on with the last step."""
        is_number = op is ops.set_prop and type(args[-1]) is int
        last, self._last_number = self._last_number, (args[:-1] if is_number else None, monotonic())
        return is_number and last[0] == args[:-1] and self._last_number[1] - last[1] < _JOIN_SECONDS

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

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
        other.append(_Step(dumps(self.doc), self.selected_id))
        step = source.pop()
        self.doc, self.selected_id = loads(step.text), step.selected_id
        self.dirty = step.text != self._saved
        self._last_number = (None, 0.0)
        self.revision += 1
        self._notify()

    def select(self, node_id: str | None) -> None:
        self.selected_id = node_id
        self._notify()

    def delete_selected(self) -> None:
        """Remove the selected component (Delete key), unless the user is typing."""
        if self.typing or self.doc is None or self.selected_id in (None, self.doc.form.id):
            return
        self.apply(ops.remove_component, self.selected_id)
        self.select(None)

    def bind_event(self, node_id: str, event: str, method_name: str) -> None:
        """Bind the event to the method and save the form; nothing when already bound so."""
        node = ops.find_node(self.doc, node_id)
        if node.events.get(event) != method_name:
            self.apply(ops.set_event, node_id, event, method_name)
            self.save()
