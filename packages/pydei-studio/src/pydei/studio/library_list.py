"""The libraries PyDEI suggests, to check: in a custom project and in the project settings."""

from collections.abc import Callable, Iterable

import flet as ft

from pydei.designer import LIBRARIES

from .strings import TEXT


def library_boxes(
    on_change: Callable[[str, bool], None], keys: Iterable[str] = LIBRARIES
) -> dict[str, ft.Checkbox]:
    """A box for each of these keys of LIBRARIES. `on_change(key, checked)`."""
    return {
        key: ft.Checkbox(
            label=TEXT[f"library_{key}"],
            value=False,
            active_color=ft.Colors.SECONDARY,
            check_color=ft.Colors.ON_SECONDARY,
            label_style=ft.TextStyle(size=15, weight=ft.FontWeight.W_600),
            on_change=lambda e, key=key: on_change(key, bool(e.control.value)),
        )
        for key in keys
    }


def library_list(boxes: dict[str, ft.Checkbox]) -> ft.Container:
    """The boxes with what each library is for. It scrolls: the list grows."""
    rows = [
        ft.Row(
            [
                ft.Container(box, width=170),
                ft.Text(TEXT[f"library_{key}_text"], size=14, expand=True),
            ]
        )
        for key, box in boxes.items()
    ]
    return ft.Container(
        ft.Column(rows, spacing=4, scroll=ft.ScrollMode.AUTO),
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=4,
        padding=12,
        expand=True,
    )
