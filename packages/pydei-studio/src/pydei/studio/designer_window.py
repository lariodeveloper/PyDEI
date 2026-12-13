"""Designer window (spec 8.2, without the toolbar): palette, tree, design area, inspector."""

import flet as ft

from pydei.designer import OperationError

from .design_area import build_design_area, build_palette
from .dialogs import show_message
from .inspector import build_inspector
from .strings import TEXT
from .tree import build_tree
from .window import Studio


def panel(title: str, content: ft.Control, **kwargs) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [ft.Text(title, weight=ft.FontWeight.BOLD), content], expand=True, spacing=4
        ),
        padding=8,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        **kwargs,
    )


async def main(page: ft.Page, studio: Studio) -> None:
    page.title = TEXT["designer_title"]
    studio.designer_page = page  # close() destroys it even before it has a layout

    def on_window_event(e: ft.WindowEvent) -> None:
        if e.type == ft.WindowEventType.CLOSE:  # closing the designer only hides it
            page.window.visible = False
            page.update()

    # Installed before any await. The window is not hidden while the project loads: the Flet
    # client ignored a later `visible = True` for a window hidden before it first showed.
    page.window.prevent_close = True
    page.window.on_event = on_window_event
    page.update()
    await studio.ready.wait()
    if studio.failed:
        return  # Studio.close() destroys this window
    state = studio.state

    no_form = ft.Text(TEXT["no_form"], color=ft.Colors.ON_SURFACE_VARIANT)
    design = ft.Column(
        [no_form, build_design_area(state, studio.open_event_method)],
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    page.add(
        ft.Row(
            [
                ft.Column(
                    [
                        panel(TEXT["palette"], build_palette(state), expand=True),
                        panel(TEXT["tree"], build_tree(state), expand=True),
                    ],
                    width=220,
                ),
                panel(TEXT["design_area"], design, expand=True),
                panel(
                    TEXT["inspector"], build_inspector(state, studio.open_event_method), width=300
                ),
            ],
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
    )

    def refresh_title() -> None:
        no_form.visible = state.form_path is None
        if state.form_path is None:
            page.title = TEXT["designer_title"]
        else:
            star = " *" if state.dirty else ""
            page.title = f"{TEXT['designer_title']} — {state.form_path.stem}{star}"
        page.update()

    state.listeners.append(refresh_title)
    refresh_title()

    def on_keyboard(e: ft.KeyboardEvent) -> None:
        if e.ctrl and e.key.upper() == "S":
            studio.save()
        elif e.key == "Delete":
            try:
                state.delete_selected()
            except OperationError as exc:
                show_message(page, str(exc))

    page.on_keyboard_event = on_keyboard

    page.update()
    studio.designer_built = True
