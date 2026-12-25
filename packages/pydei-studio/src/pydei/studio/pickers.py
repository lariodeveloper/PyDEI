"""Dialogs that choose a color or a font for the Object Inspector."""

import asyncio
import colorsys
from collections.abc import Callable

import flet as ft

from pydei.core import COLOR_ROLES
from pydei.runtime.renderer import flet_color

from .fonts import installed_fonts
from .strings import TEXT

_HUES = 12
_LIGHTNESS = (0.9, 0.75, 0.6, 0.45, 0.3)


def _fixed_colors() -> list[list[str]]:
    """A row of greys, from white to black, and one row of hues for each lightness."""

    def color(hue: float, light: float, saturation: float) -> str:
        return "#" + "".join(
            f"{round(c * 255):02x}" for c in colorsys.hls_to_rgb(hue, light, saturation)
        )

    greys = [color(0, 1 - i / (_HUES - 1), 0) for i in range(_HUES)]
    return [greys, *([color(i / _HUES, light, 0.7) for i in range(_HUES)] for light in _LIGHTNESS)]


FIXED_COLORS = _fixed_colors()


def color_square(value: str | None, size: int = 16) -> ft.Control:
    """The color as the app shows it, whatever the Studio's theme; crossed out if automatic."""
    if value is None:
        return ft.Icon(ft.Icons.FORMAT_COLOR_RESET, size=size, color=ft.Colors.ON_SURFACE_VARIANT)
    return ft.Container(
        ft.Container(
            width=size,
            height=size,
            bgcolor=flet_color(value),
            border_radius=3,
            border=ft.Border.all(1, ft.Colors.OUTLINE),
        ),
        theme=ft.Theme(),
        theme_mode=ft.ThemeMode.SYSTEM,
    )


async def _choose(page: ft.Page, title: str, content: Callable) -> str | None:
    """Show a dialog with `content(choose)`. "" is automatic, None is cancelled."""
    future: asyncio.Future[str | None] = asyncio.get_running_loop().create_future()

    def close(value: str | None) -> None:
        if not future.done():
            future.set_result(value)
            page.pop_dialog()

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(title),
            content=content(close),
            actions=[
                ft.TextButton(TEXT["set_automatic"], on_click=lambda e: close("")),
                ft.TextButton(TEXT["cancel"], on_click=lambda e: close(None)),
            ],
            # A click outside closes it without a button.
            on_dismiss=lambda e: future.done() or future.set_result(None),
        )
    )
    return await future


async def pick_color(page: ft.Page, current: str | None) -> str | None:
    def content(choose: Callable[[str], None]) -> ft.Control:
        def named(role: str) -> ft.Control:
            text = ft.Text(role, size=12, no_wrap=True, color=ft.Colors.ON_SURFACE)
            text.weight = ft.FontWeight.BOLD if role == current else None
            return ft.TextButton(
                ft.Row([color_square(role), text], spacing=8),
                width=205,
                height=30,
                on_click=lambda e: choose(role),
            )

        def fixed(color: str) -> ft.Control:
            return ft.IconButton(
                color_square(color, 22),
                width=28,
                height=28,
                padding=0,
                tooltip=color,
                on_click=lambda e: choose(color),
            )

        return ft.Column(
            [
                ft.Text(TEXT["theme_colors"], size=12, weight=ft.FontWeight.W_600),
                ft.Row([named(role) for role in COLOR_ROLES], wrap=True, spacing=0, run_spacing=0),
                ft.Text(TEXT["fixed_colors"], size=12, weight=ft.FontWeight.W_600),
                *(ft.Row([fixed(color) for color in row], spacing=0) for row in FIXED_COLORS),
            ],
            width=640,
            tight=True,
            spacing=2,
            scroll=ft.ScrollMode.AUTO,
        )

    return await _choose(page, TEXT["choose_color"], content)


async def pick_font(page: ft.Page, current: str) -> str | None:
    fonts = installed_fonts()

    def content(choose: Callable[[str], None]) -> ft.Control:
        names = ft.ListView(expand=True, item_extent=34)

        def line(name: str) -> ft.Control:
            text = ft.Text(name, size=15, no_wrap=True, color=ft.Colors.ON_SURFACE)
            text.font_family = None if fonts[name] else name  # symbols cannot be read
            text.weight = ft.FontWeight.BOLD if name == current else None
            return ft.TextButton(ft.Row([text]), on_click=lambda e: choose(name))

        def show(e: ft.Event | None) -> None:
            wanted = (search.value or "").strip().lower()
            names.controls = [line(name) for name in fonts if wanted in name.lower()]
            if e is not None:
                names.update()

        search = ft.TextField(
            hint_text=TEXT["search_fonts"],
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            text_size=13,
            autofocus=True,
            on_change=show,
        )
        show(None)
        stretch = ft.CrossAxisAlignment.STRETCH
        return ft.Column([search, names], width=360, height=420, horizontal_alignment=stretch)

    return await _choose(page, TEXT["choose_font"], content)
