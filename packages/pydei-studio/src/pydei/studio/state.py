"""State of the Studio: the open project and form. No Flet here, so it is testable."""

from collections.abc import Callable
from pathlib import Path

from pydei.core import FormDocument, Issue, load_form, save_form
from pydei.designer import (
    FileOpError,
    Project,
    create_form,
    default_handler_name,
    delete,
    ensure_method,
    ops,
    rename,
    user_class_name,
    user_path,
    write_ui_module,
)


class StudioState:
    def __init__(self, project: Project) -> None:
        self.project = project
        self.form_path: Path | None = None
        self.doc: FormDocument | None = None
        self.selected_id: str | None = None
        self.dirty = False
        self.typing = False  # a text field has focus: keys edit text, not the form
        self.listeners: list[Callable[[], None]] = []

    def _notify(self) -> None:
        for listener in list(self.listeners):
            listener()

    def open_form(self, path: Path) -> list[Issue]:
        """Open a form; raises FormError if it cannot be read. Returns the warnings."""
        doc, warnings = load_form(path)
        self.form_path, self.doc = path, doc
        self.selected_id = None
        self.dirty = False
        self._notify()
        return warnings

    def close_form(self) -> None:
        self.form_path = self.doc = self.selected_id = None
        self.dirty = False
        self._notify()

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
        save_form(self.doc, self.form_path)
        write_ui_module(self.form_path, self.doc)
        self.dirty = False
        self._notify()

    def new_form(self, name: str) -> Path:
        path = create_form(self.project.root / "src" / "forms", name)
        self.open_form(path)
        return path

    def apply(self, op: Callable[..., object], *args: object) -> object:
        """Run an operation from `pydei.designer.ops` on the open document."""
        result = op(self.doc, *args)
        self.dirty = True
        self._notify()
        return result

    def select(self, node_id: str | None) -> None:
        self.selected_id = node_id
        self._notify()

    def delete_selected(self) -> None:
        """Remove the selected component (Delete key), unless the user is typing."""
        if self.typing or self.doc is None or self.selected_id in (None, self.doc.form.id):
            return
        self.apply(ops.remove_component, self.selected_id)
        self.select(None)

    def create_event_handler(
        self, node_id: str, event: str, is_async: bool, method_name: str | None = None
    ) -> str:
        """Bind the event, save, and add the method to the user's .py. Returns the method name."""
        node = ops.find_node(self.doc, node_id)
        name = method_name or default_handler_name(node.name, event)
        self.apply(ops.set_event, node_id, event, name)
        self.save()
        ensure_method(
            user_path(self.form_path), user_class_name(self.form_path.stem), name, is_async
        )
        return name
