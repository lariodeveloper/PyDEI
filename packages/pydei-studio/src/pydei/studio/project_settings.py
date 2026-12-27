"""Project > Project Settings…: the data of the app and its libraries
(spec 2026-12-27-project-settings)."""

import os
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from pathlib import Path

import flet as ft

from pydei.core import FormError, load_form, save_form
from pydei.designer import (
    AppInfo,
    CodeEditError,
    FileOpError,
    ProjectError,
    delete,
    importers,
    libraries_in,
    list_forms,
    ops,
    plan_main_form,
    read_app_info,
    read_code,
    rename_in_file,
    set_main_form,
    write_app_info,
)

from .app_icon import ICON_TYPES, IconError, icon_path, preview, to_ico
from .code_sync import changed_lines
from .dialogs import ask, choose, show_error
from .library_list import library_boxes, library_list
from .state import StudioState
from .strings import TEXT

_FIELDS = ("name", "version", "description", "company", "copyright")
_ERRORS = (ProjectError, CodeEditError, FileOpError, FormError, IconError, OSError)


@dataclass(frozen=True)
class Settings:
    info: AppInfo
    icon: bytes | None  # an .ico
    main_form: str  # from the project's folder, with /
    libraries: frozenset[str]


async def pick_icon() -> Path | None:
    files = await ft.FilePicker().pick_files(
        dialog_title=TEXT["choose_icon"],
        file_type=ft.FilePickerFileType.CUSTOM,
        allowed_extensions=list(ICON_TYPES),
    )
    return Path(files[0].path) if files else None


class SettingsDialog:
    """Nothing changes in the project before Save. `save(settings)` answers False to stay."""

    def __init__(
        self,
        page: ft.Page,
        settings: Settings,
        forms: list[str],
        locked: str | None,
        save: Callable[[Settings], Awaitable[bool]],
        pick: Callable[[], Awaitable[Path | None]] = pick_icon,
    ) -> None:
        """`locked`: why the libraries can't change now."""
        self.page = page
        self._save = save
        self._pick = pick
        self._saving = False
        self.icon = settings.icon
        self.fields = {
            name: ft.TextField(
                label=TEXT[f"app_{name}"], value=getattr(settings.info, name), dense=True
            )
            for name in _FIELDS
        }
        self.main_form = ft.Dropdown(
            label=TEXT["main_form"],
            value=settings.main_form,
            options=[
                ft.DropdownOption(key=form, text=form)
                for form in dict.fromkeys([settings.main_form, *forms])
            ],
            dense=True,
            expand=True,
            menu_height=300,
        )
        self.boxes = library_boxes(lambda key, checked: None)
        for key, box in self.boxes.items():
            box.value = key in settings.libraries
            box.disabled = locked is not None
        self.picture = ft.Container(
            width=56,
            height=56,
            alignment=ft.Alignment.CENTER,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=4,
        )
        self.remove_button = ft.TextButton(TEXT["remove_icon"], on_click=self.remove_icon)
        self.libraries_text = ft.Text(locked or TEXT["libraries_text"], size=14)
        self.error = ft.Text(color=ft.Colors.ERROR, visible=False, selectable=True)
        self._draw_icon()

    def show(self) -> None:
        icon = ft.Row(
            [
                self.picture,
                ft.TextButton(TEXT["choose_icon_button"], on_click=self.choose_icon),
                self.remove_button,
            ]
        )
        application = ft.Column(
            [icon, *self.fields.values(), ft.Row([self.main_form])],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        libraries = ft.Column([self.libraries_text, library_list(self.boxes)], spacing=12)
        # the padding keeps the first field's label and the scroll bar clear of the edges
        views = [
            ft.Container(view, padding=ft.Padding.only(top=16, right=12))
            for view in (application, libraries)
        ]
        tabs = [ft.Tab(label=TEXT["application"]), ft.Tab(label=TEXT["libraries"])]
        body = ft.Tabs(
            length=2,
            expand=True,
            content=ft.Column(
                [ft.TabBar(tabs=tabs), ft.TabBarView(controls=views, expand=True)], spacing=0
            ),
        )
        self.page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(TEXT["project_settings"]),
                content=ft.Container(ft.Column([body, self.error]), width=640, height=500),
                actions=[
                    ft.TextButton(TEXT["save"], on_click=self.on_save),
                    ft.TextButton(TEXT["cancel"], on_click=self.cancel),
                ],
            )
        )

    def _draw_icon(self) -> None:
        shown = preview(self.icon) if self.icon is not None else None
        self.picture.content = (
            ft.Image(src=shown, width=48, height=48, semantics_label=TEXT["app_icon"])
            if shown
            else ft.Icon(ft.Icons.IMAGE_OUTLINED, color=ft.Colors.ON_SURFACE_VARIANT)
        )
        self.remove_button.disabled = self.icon is None

    def _show_error(self, text: str) -> None:
        self.error.value, self.error.visible = text, bool(text)
        self.page.update()

    async def choose_icon(self, e: ft.Event | None = None) -> None:
        source = await self._pick()
        if source is None:
            return
        try:
            self.icon = to_ico(source)
        except (IconError, OSError) as exc:
            self._show_error(str(exc))
            return
        self._draw_icon()
        self._show_error("")

    def remove_icon(self, e: ft.Event | None = None) -> None:
        self.icon = None
        self._draw_icon()
        self.page.update()

    def settings(self) -> Settings:
        return Settings(
            AppInfo(**{name: (field.value or "").strip() for name, field in self.fields.items()}),
            self.icon,
            self.main_form.value,
            frozenset(key for key, box in self.boxes.items() if box.value),
        )

    async def on_save(self, e: ft.Event | None = None) -> None:
        if self._saving:  # a second click
            return
        self._saving = True
        try:
            done = await self._save(self.settings())
        except _ERRORS as exc:
            self._show_error(str(exc))
            return
        finally:
            self._saving = False
        if done:
            self.page.pop_dialog()

    def cancel(self, e: ft.Event | None = None) -> None:
        self.page.pop_dialog()


def _forms(root: Path, paths: list[Path]) -> list[str]:
    """The ones the app can start with: not a Dialog, nor one that can't be read."""
    found = []
    for path in paths:
        try:
            if load_form(path)[0].form.type == "Form":
                found.append(path.relative_to(root).as_posix())
        except (FormError, OSError):
            continue
    return found


def _retitle(state: StudioState, form: Path, old: str, new: str) -> None:
    """The window follows the name of the app, unless its title is another one."""
    is_open = state.form_path == form
    doc = state.doc if is_open else load_form(form)[0]
    if doc.form.props.get("title") != old:
        return
    titles = {doc.form.id: new}
    if is_open:
        saved = not state.dirty
        state.apply(ops.set_props, "title", titles)
        if saved:  # else it is saved with the other changes
            state.save()
    else:
        ops.set_props(doc, "title", titles)
        save_form(doc, form)


async def open_settings(
    page: ft.Page,
    studio,
    locked: str | None,
    install: Callable[[set[str], set[str]], Awaitable[None]],
) -> None:
    """`install(add, remove)` starts after the window closes, with keys of LIBRARIES."""
    state, editor = studio.state, studio.editor
    root = state.project.root
    main = root / "src" / "main.py"
    icon_file = icon_path(root)

    async def saved(path: Path) -> bool:
        tab = editor.tabs.find(path)
        return tab is None or await editor.save(tab)

    if not await saved(root / "pyproject.toml"):
        return
    try:
        before = Settings(
            read_app_info(root),
            icon_file.read_bytes() if icon_file.is_file() else None,
            Path(os.path.relpath(state.project.main_form, root)).as_posix(),
            frozenset(libraries_in(root)),
        )
        forms = _forms(root, list_forms(state.project))
    except (ProjectError, OSError) as exc:
        await show_error(page, TEXT["error"], str(exc))
        return

    async def confirm_main(form: Path):
        """The change of src/main.py; None if the user does it, False to give up."""
        if not await saved(main):
            return False
        try:
            plan = plan_main_form(state.project, form, read_code(main))
        except (CodeEditError, OSError):
            plan = None
        title = TEXT["change_main_form"]
        if plan is None:
            message = TEXT["main_by_hand"].format(form=form.stem)
            return None if await ask(page, title, message, TEXT["ok"], TEXT["cancel"]) else False
        lines = changed_lines("src/main.py", plan.text, plan.edits)
        options = [TEXT["change"], TEXT["cancel"]]
        return plan if await choose(page, title, lines, options) == 0 else False

    async def save(new: Settings) -> bool:
        project = state.project
        form = root / new.main_form
        plan = None
        if new.main_form != before.main_form:
            plan = await confirm_main(form)
            if plan is False:
                return False
        add, remove = new.libraries - before.libraries, before.libraries - new.libraries
        if users := importers(root, remove):
            names = "\n".join(path.relative_to(root).as_posix() for path in users)
            message = TEXT["still_imported"].format(files=names)
            title = TEXT["remove_libraries"]
            if not await ask(page, title, message, TEXT["remove"], TEXT["cancel"]):
                return False
        if plan and read_code(main) != plan.text:
            raise CodeEditError(TEXT["main_changed"])

        write_app_info(root, before.info, new.info)
        if plan:
            rename_in_file(main, plan.edits)
        if new.main_form != before.main_form:
            set_main_form(root, new.main_form)
            state.project = replace(project, main_form=form)
        if new.icon != before.icon:
            if new.icon is not None:
                icon_file.parent.mkdir(parents=True, exist_ok=True)
                icon_file.write_bytes(new.icon)
            else:
                delete(project, icon_file)  # to the Recycle Bin
        if new.info.name != before.info.name and new.main_form in forms:
            _retitle(state, form, before.info.name, new.info.name)
        await editor.check_disk()  # the files may be open
        studio.files_changed()
        if add or remove:
            page.run_task(install, set(add), set(remove))
        return True

    SettingsDialog(page, before, forms, locked, save).show()
