"""Main window of the Studio (spec 8.2): toolbar and panels."""

from pathlib import Path

import flet as ft

from pydei.core import FormError
from pydei.designer import (
    OperationError,
    ProjectError,
    create_project,
    list_forms,
    load_project,
    ops,
    project_name_from_folder,
)

from .design_area import build_design_area, build_palette
from .dialogs import ask, ask_text, show_error, show_message
from .inspector import build_inspector
from .runner import AppRunner
from .state import StudioState
from .strings import TEXT
from .tree import build_tree


def panel(title: str, content: ft.Control, **kwargs) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [ft.Text(title, weight=ft.FontWeight.BOLD), content], expand=True, spacing=4
        ),
        padding=8,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        **kwargs,
    )


async def studio_main(page: ft.Page, project_path: Path) -> None:
    page.title = TEXT["app_title"]
    page.window.maximized = True
    try:
        project = load_project(project_path)
    except ProjectError as exc:
        await show_error(page, TEXT["error"], str(exc))
        await page.window.close()
        return
    if project is None:
        message = TEXT["create_project_prompt"].format(path=project_path)
        if not await ask(page, TEXT["create_project_title"], message):
            await page.window.close()
            return
        try:
            project = create_project(project_path, project_name_from_folder(project_path))
        except ProjectError as exc:
            await show_error(page, TEXT["error"], str(exc))
            await page.window.close()
            return

    state = StudioState(project)
    runner = AppRunner(project.root)

    async def open_form(path: Path) -> None:
        try:
            warnings = state.open_form(path)
        except (FormError, OSError) as exc:
            await show_error(page, TEXT["cannot_open_form"].format(name=path.name), str(exc))
            return
        if warnings:
            text = "; ".join(f"{w.path}: {w.message}" for w in warnings)
            show_message(page, TEXT["form_warnings"].format(warnings=text))

    async def can_discard() -> bool:
        return not state.dirty or await ask(page, TEXT["app_title"], TEXT["unsaved_changes"])

    async def on_new_form(e: ft.Event) -> None:
        if not await can_discard():
            return
        name = await ask_text(page, TEXT["new_form"], TEXT["new_form_prompt"])
        if name:
            try:
                state.new_form(name)
            except ProjectError as exc:
                show_message(page, str(exc))

    def open_item(path: Path) -> ft.PopupMenuItem:
        async def on_click(e: ft.Event) -> None:
            if path != state.form_path and await can_discard():
                await open_form(path)

        return ft.PopupMenuItem(content=str(path.relative_to(project.root)), on_click=on_click)

    open_menu = ft.PopupMenuButton(content=ft.Text(TEXT["open_form"]), items=[])

    def on_open_menu(e: ft.Event) -> None:
        open_menu.items = [open_item(p) for p in list_forms(project)]
        open_menu.update()

    open_menu.on_open = on_open_menu

    def save() -> None:
        if state.doc is not None:
            state.save()

    def on_run(e: ft.Event) -> None:
        save()
        runner.start()
        show_message(page, TEXT["app_running"])

    toolbar = ft.Row(
        [
            ft.Button(TEXT["new_form"], on_click=on_new_form),
            open_menu,
            ft.Button(TEXT["save"], on_click=lambda e: save()),
            ft.Button(TEXT["run"], icon=ft.Icons.PLAY_ARROW, on_click=on_run),
            ft.Button(TEXT["stop"], icon=ft.Icons.STOP, on_click=lambda e: runner.stop()),
        ]
    )

    palette_slot = build_palette(state)
    tree_slot = build_tree(state)
    design_slot = build_design_area(state)
    inspector_slot = build_inspector(state)

    page.add(
        toolbar,
        ft.Row(
            [
                ft.Column(
                    [
                        panel(TEXT["palette"], palette_slot, expand=True),
                        panel(TEXT["tree"], tree_slot, expand=True),
                    ],
                    width=220,
                ),
                panel(TEXT["design_area"], design_slot, expand=True),
                panel(TEXT["inspector"], inspector_slot, width=300),
            ],
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )

    def refresh_title() -> None:
        if state.form_path is None:
            page.title = TEXT["app_title"]
        else:
            star = " *" if state.dirty else ""
            page.title = f"{TEXT['app_title']} — {state.form_path.stem}{star}"
        page.update()

    state.listeners.append(refresh_title)

    def on_keyboard(e: ft.KeyboardEvent) -> None:
        if e.ctrl and e.key.upper() == "S":
            save()
        elif e.key == "Delete" and state.doc is not None:
            if state.selected_id not in (None, state.doc.form.id):
                try:
                    state.apply(ops.remove_component, state.selected_id)
                except OperationError as exc:
                    show_message(page, str(exc))
                state.select(None)

    page.on_keyboard_event = on_keyboard

    async def on_window_event(e: ft.WindowEvent) -> None:
        if e.type == ft.WindowEventType.CLOSE and await can_discard():
            runner.stop()
            await page.window.destroy()

    page.window.prevent_close = True
    page.window.on_event = on_window_event
    page.update()

    await open_form(project.main_form)
