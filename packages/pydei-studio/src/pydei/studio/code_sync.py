"""Names changed in the form and in its .py together (spec 2026-12-26-events-sync).

The code changes first, and only after the user has seen the lines: a failed or refused edit
leaves the form as it was. An open tab wins over the file on disk, as in `event_flow`.
"""

from collections.abc import Callable, Coroutine
from pathlib import Path

import flet as ft

from pydei.core import FormError, is_valid_method_name
from pydei.designer import (
    CodeEditError,
    FormMethods,
    FormRename,
    NameEdit,
    OperationError,
    ProjectError,
    default_handler_name,
    form_methods,
    ops,
    plan_form_rename,
    plan_rename,
    read_code,
    rename_form,
    rename_in_file,
    ui_path,
    user_class_name,
    user_path,
)

from .dialogs import ask_text, choose, show_error, show_message
from .strings import TEXT
from .theme import CODE_FONT


def _utf16(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _lines(text: str, edits: list[NameEdit]) -> list[ft.Control]:
    """Each line that changes, before and after."""
    lines = text.split("\n")
    rows = []
    for number in dict.fromkeys(e.line for e in edits):
        old = new = lines[number - 1]
        for e in reversed([e for e in edits if e.line == number]):
            new = new[: e.column - 1] + e.new + new[e.column - 1 + len(e.old) :]
        for sign, line in (("-", old), ("+", new)):
            muted = ft.Colors.ON_SURFACE_VARIANT if sign == "-" else None
            shown = f"{number:>4} {sign} {line.strip()}"
            rows.append(ft.Text(shown, size=12, font_family=CODE_FONT, color=muted))
    return rows


def _box(rows: list[ft.Control]) -> ft.Control:
    return ft.Container(
        ft.Column(rows, spacing=2, tight=True, scroll=ft.ScrollMode.AUTO),
        width=640,
        height=min(len(rows) * 20, 360),
    )


def changed_lines(name: str, text: str, edits: list[NameEdit]) -> ft.Control:
    """What changes in a file, to confirm."""
    return _box([ft.Text(name, size=13, weight=ft.FontWeight.BOLD), *_lines(text, edits)])


class CodeSync:
    """`studio` gives the state, the editor, the designer's page and the lock of the events."""

    def __init__(self, studio) -> None:
        self.studio = studio
        self.methods: FormMethods | None = None  # of the open form; None: not known
        self.on_methods: Callable[[], None] = lambda: None

    @property
    def state(self):
        return self.studio.state

    async def _code(self) -> tuple[Path, str]:
        """The form's .py and its text ("" when there is no file)."""
        path = user_path(self.state.form_path)
        editor = self.studio.editor
        text = await editor.text_of(path) if editor is not None else None
        if text is None:
            text = read_code(path) if path.exists() else ""
        return path, text

    def _class_name(self) -> str:
        return user_class_name(self.state.form_path.stem)

    async def refresh(self) -> None:
        """Read which methods the code has."""
        methods = None
        if self.state.form_path is not None:
            class_name = self._class_name()
            try:
                methods = form_methods((await self._code())[1], class_name)
            except (CodeEditError, OSError):  # shown when the user does something with the code
                pass
        if methods != self.methods:  # else a click on its way would lose its button
            self.methods = methods
            self.on_methods()

    async def _run(self, action: Coroutine, page: ft.Page | None = None) -> None:
        async with self.studio.event_lock:
            try:
                await action
            except (CodeEditError, FormError, OperationError, ProjectError, OSError) as exc:
                await show_error(page or self.studio.designer_page, TEXT["error"], str(exc))
            finally:
                self.state.typing = False
        await self.refresh()

    async def rename_component(self, node_id: str, new: str) -> None:
        await self._run(self._rename_component(node_id, new))

    async def rename_method(self, old: str) -> None:
        await self._run(self._rename_method(old))

    async def rename_form(self, page: ft.Page, form_path: Path, new: str) -> None:
        """`page`: the window that asks."""
        if self.studio.editor is None:
            show_message(page, TEXT["still_starting"])
            return
        await self._run(self._rename_form(page, form_path, new), page)

    async def undo(self) -> None:
        await self._run(self._step(back=True))

    async def redo(self) -> None:
        await self._run(self._step(back=False))

    def unbind(self, node_id: str, event: str) -> None:
        method = ops.find_node(self.state.doc, node_id).events[event]
        self.state.bind_event(node_id, event, "")
        written = self.methods is not None and method in self.methods.names
        if written and method not in self.state.methods():
            self.show_left([method])

    def show_left(self, methods: list[str]) -> None:
        """Methods that no event uses any more: they are the user's, so they stay."""
        file = user_path(self.state.form_path).name
        text = TEXT["methods_stay"].format(file=file, methods=", ".join(methods))
        show_message(self.studio.designer_page, text)

    async def _rename_component(self, node_id: str, new: str) -> None:
        doc = self.state.doc
        node = ops.find_node(doc, node_id) if doc else None
        if node is None:
            return
        ops.check_component_name(doc, node_id, new)  # before the code changes
        written = form_methods((await self._code())[1], self._class_name())
        methods = {
            method: default_handler_name(new, event)
            for event, method in node.events.items()
            if method == default_handler_name(node.name, event)
            and written is not None
            and method in written.names
        }
        # One that the code does not have, but it has the one with the new name.
        rebound = {
            method: default_handler_name(new, event)
            for event, method in node.events.items()
            if written is not None
            and written.complete
            and method == default_handler_name(node.name, event)
            and method not in written.names
            and default_handler_name(new, event) in written.names
        }
        names = {node.name: new}
        renamed = await self._rename_code(names | methods)
        if renamed is None:
            return
        if renamed:
            names |= methods
        self.state.apply(ops.rename_component, node_id, new, rebound | (methods if renamed else {}))
        self.state.note_rename(names)
        if renamed:
            self.studio.save()

    async def _rename_method(self, old: str) -> None:
        self.state.typing = True
        page, title = self.studio.designer_page, TEXT["rename_method_title"]
        new = await ask_text(page, title, TEXT["method_name"], old, TEXT["rename"])
        if not new or new == old:
            return
        if not is_valid_method_name(new):
            raise CodeEditError(TEXT["invalid_method"].format(name=new))
        if await self._rename_code({old: new}, form_only=False) is None:
            return
        self.state.apply(ops.rename_method, old, new)
        self.state.note_rename({old: new})
        self.studio.save()

    async def _step(self, back: bool) -> None:
        state = self.state
        names = state.undo_names if back else state.redo_names
        step, opposite = (state.undo, state.redo) if back else (state.redo, state.undo)
        left = [m for m in step() or [] if m not in names]
        if left:
            self.show_left(left)
        if names:
            renamed = await self._rename_code(names)
            if renamed is None:
                opposite()
            elif renamed:
                self.studio.save()

    async def _rename_code(self, names: dict[str, str], form_only: bool = True) -> bool | None:
        """Show what changes in the code and change it. False: only the form changes, by choice
        or because the code doesn't use the names. None: cancelled."""
        page, doc = self.studio.designer_page, self.state.doc
        if self.studio.editor is not None:
            await self.studio.editor.check_disk()  # settle a change on disk before editing
        path, text = await self._code()
        title = TEXT["rename_in"].format(file=path.name)
        options = [TEXT["rename"], TEXT["only_form"], TEXT["cancel"]]
        try:
            edits = plan_rename(text, self._class_name(), names)
        except CodeEditError as exc:
            if not form_only:
                raise
            edits, options = [], options[1:]
            message = TEXT["code_stays"].format(reason=exc)
        else:
            if not edits:
                return False
            message = _box(_lines(text, edits))
            if not form_only:
                options.remove(TEXT["only_form"])
        self.state.typing = True  # the keys are not for the form
        choice = await choose(page, title, message, options)
        answer = options[choice] if choice is not None else TEXT["cancel"]
        if self.state.doc is not doc:  # another form was opened from the main window
            raise CodeEditError(TEXT["changed_meanwhile"])
        if answer != TEXT["rename"]:
            return None if answer == TEXT["cancel"] else False
        if (await self._code())[1] != text:
            raise CodeEditError(TEXT["changed_meanwhile"])
        editor = self.studio.editor
        if editor is not None and editor.tabs.find(path) is not None:
            lines = text.split("\n")
            await editor.edit(
                path,
                [
                    {  # Monaco counts in UTF-16
                        "line": e.line,
                        "column": _utf16(lines[e.line - 1][: e.column - 1]) + 1,
                        "length": _utf16(e.old),
                        "text": e.new,
                    }
                    for e in edits
                ],
            )
        else:
            rename_in_file(path, edits)
        return True

    async def _plan_form(self, form_path: Path, new: str) -> FormRename:
        state, editor = self.state, self.studio.editor
        dirty = [tab.path for tab in editor.tabs.dirty_tabs()]
        texts = {path: await editor.text_of(path) for path in dirty}
        doc = state.doc if state.form_path == form_path else None
        return plan_form_rename(state.project, form_path, new, texts, doc)

    async def _rename_form(self, page: ft.Page, form_path: Path, new: str) -> None:
        state, editor = self.state, self.studio.editor
        await editor.check_disk()
        plan = await self._plan_form(form_path, new)
        moved = [(way(plan.old), way(plan.new)) for way in (Path, user_path, ui_path)]
        written = {f.path for f in plan.files} | {old for old, _ in moved}
        if plan.config:
            written.add(state.project.root / "pyproject.toml")
        tabs = [tab for tab in editor.tabs.dirty_tabs() if tab.path in written]
        saved = [tab.path.name for tab in tabs]
        views = {*plan.views}
        if state.form_path is not None and state.form_path.parent == form_path.parent:
            nodes = state.doc.iter_nodes()  # it can have what is not in its file yet
            if any(n.type == "FormView" and n.props.get("form") == plan.old.stem for n in nodes):
                views.add(state.form_path)
        shows_it = state.form_path in views
        if (state.form_path == form_path or shows_it) and state.dirty:
            saved.append(state.form_path.name)

        rows = []
        for file in plan.files:
            name = file.path.relative_to(state.project.root).as_posix()
            rows.append(ft.Text(name, size=13, weight=ft.FontWeight.BOLD))
            rows += _lines(file.text, file.edits)
        notes = [TEXT["config_changes"]] if plan.config else []
        if saved:
            notes.append(TEXT["saved_first"].format(names=", ".join(saved)))
        notes += [TEXT["form_view_changes"].format(name=path.stem) for path in sorted(views)]
        rows += [ft.Text(note, size=13) for note in notes]
        state.typing = True
        title = TEXT["rename_form"].format(old=plan.old.stem, new=new)
        if await choose(page, title, _box(rows), [TEXT["rename"], TEXT["cancel"]]) != 0:
            return

        if (state.form_path == form_path or shows_it) and state.dirty:
            state.save()
        for tab in tabs:
            if not await editor.save(tab):
                return
        now = await self._plan_form(form_path, new)
        if [(f.path, f.edits) for f in now.files] != [(f.path, f.edits) for f in plan.files]:
            raise CodeEditError(TEXT["changed_meanwhile"])
        state.project = rename_form(state.project, now)
        for old_path, new_path in moved:
            await editor.renamed(old_path, new_path)
        await editor.check_disk()  # the tabs show the new names
        if state.form_path == form_path:
            state.form_moved(plan.new)
        elif shows_it:
            state.open_form(state.form_path)
        self.studio.form_renamed(plan.old, plan.new)
