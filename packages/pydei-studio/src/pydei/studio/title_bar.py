"""The bar at the top of the main window: logo, name and menu. Also on the start screen."""

from collections.abc import Callable
from pathlib import Path

import flet as ft

from .assets import logo_path
from .dialogs import show_error
from .strings import TEXT
from .theme import MODES, is_dark


def menu(label: str, items: list) -> ft.SubmenuButton:
    """`items`: (text, on_click) pairs, or ready controls."""
    return ft.SubmenuButton(
        content=ft.Text(label),
        controls=[
            item
            if isinstance(item, ft.Control)
            else ft.MenuItemButton(content=ft.Text(item[0]), on_click=item[1])
            for item in items
        ],
    )


def theme_menu(studio) -> ft.SubmenuButton:
    async def choose_theme(name: str) -> None:
        await studio.set_theme(MODES[name])

    names = ("dark", "light", "system")
    return menu(
        TEXT["theme"], [(TEXT[f"theme_{n}"], lambda e, n=n: choose_theme(n)) for n in names]
    )


def recent_menu(roots: list[Path], on_open: Callable) -> ft.SubmenuButton:
    """`on_open(root)`, a coroutine function."""
    found = menu(TEXT["recent_projects"], [(str(r), lambda e, r=r: on_open(r)) for r in roots])
    found.disabled = not roots
    return found


def title_bar(page: ft.Page, studio, menus: list[ft.SubmenuButton]) -> ft.Container:
    """`menus`, plus Help. The logo follows the theme."""

    async def on_about(e: ft.Event) -> None:
        logo = ft.Image(src=str(logo_path(is_dark(page))), width=48, height=48)
        await show_error(page, TEXT["about"], TEXT["about_text"], icon=logo)

    logo = ft.Image(src=str(logo_path(is_dark(page))), width=16, height=16)

    def swap_logo() -> None:
        logo.src = str(logo_path(is_dark(page)))

    studio.on_theme = swap_logo
    page.on_platform_brightness_change = lambda e: studio.system_theme_changed()
    bar = ft.MenuBar(
        controls=[*menus, menu(TEXT["menu_help"], [(TEXT["about"], on_about)])],
        style=ft.MenuStyle(bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, elevation=0),
    )
    return ft.Container(
        ft.Row(
            [logo, ft.Text("PyDEI", weight=ft.FontWeight.W_600), bar],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        padding=ft.Padding.only(left=12),
        border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
    )
