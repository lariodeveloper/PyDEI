"""Designer window (spec 8.2, without the toolbar): palette, tree, design area, inspector."""

import flet as ft

from pydei.designer import OperationError

from .assets import LOGO_ICO
from .design_area import build_design_area
from .dialogs import show_message
from .inspector import Inspector
from .palette import Palette
from .strings import TEXT
from .theme import apply_theme
from .tree import build_tree
from .window import Studio


def panel(title: str, content: ft.Control, **kwargs) -> ft.Container:
    header = ft.Text(title, size=12, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE_VARIANT)
    return ft.Container(
        content=ft.Column([header, content], expand=True, spacing=6), padding=8, **kwargs
    )


async def main(page: ft.Page, studio: Studio) -> None:
    page.title = TEXT["designer_title"]
    page.window.icon = str(LOGO_ICO)
    page.bgcolor = ft.Colors.SURFACE
    apply_theme(page, studio.theme_mode)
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
    apply_theme(page, studio.theme_mode)  # the main window has read the saved choice by now

    no_form = ft.Text(TEXT["no_form"], color=ft.Colors.ON_SURFACE_VARIANT)
    # The form keeps the runtime's default look, whatever the Studio theme (as in Delphi). The
    # Card is a Material: it resets the default text style, which a theme alone leaves alone.
    surface = ft.Container(
        ft.Card(
            build_design_area(state, studio.open_event_method),
            bgcolor=ft.Colors.SURFACE,
            elevation=0,
            margin=0,
            shape=ft.RoundedRectangleBorder(radius=0),
            expand=True,
        ),
        theme=ft.Theme(),
        theme_mode=ft.ThemeMode.SYSTEM,
        expand=True,
    )
    design = ft.Column(
        [no_form, surface],
        expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    palette = Palette(state)
    inspector = Inspector(state, studio.open_event_method)
    page.add(
        ft.Row(
            [
                ft.Column(
                    [
                        panel(TEXT["palette"], palette.control, expand=True),
                        ft.Divider(height=1),
                        panel(TEXT["tree"], build_tree(state), expand=True),
                    ],
                    width=220,
                    spacing=0,
                ),
                ft.VerticalDivider(width=1),
                panel(TEXT["design_area"], design, expand=True),
                ft.VerticalDivider(width=1),
                panel(TEXT["inspector"], inspector.control, width=300),
            ],
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=0,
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
        elif e.key == "Escape":
            palette.clear_search()
            inspector.clear_search()
        elif e.key == "Delete":
            try:
                state.delete_selected()
            except OperationError as exc:
                show_message(page, str(exc))

    page.on_keyboard_event = on_keyboard

    page.update()
    studio.designer_built = True
