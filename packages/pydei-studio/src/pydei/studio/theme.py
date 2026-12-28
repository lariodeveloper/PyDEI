"""Studio look (spec 2026-12-13-visual-identity): direction C, Python blue and gold.

The only module allowed to hold colour literals. Every other Studio module
colours its controls through ``ft.Colors.<ColorScheme role>``, so switching
Dark/Light/System restyles everything without rebuilding controls.
"""

from dataclasses import dataclass

import flet as ft


@dataclass(frozen=True)
class Tokens:
    canvas: str
    chrome: str
    editor: str
    border: str
    text: str
    muted: str
    selection: str
    accent: str
    on_accent: str
    status: str
    blue: str
    error: str
    # the console's text
    green: str
    yellow: str
    purple: str
    cyan: str


DARK = Tokens(
    canvas="#17202b",
    chrome="#121a23",
    editor="#1b2531",
    border="#22303e",
    text="#dbe3ec",
    muted="#7f8fa1",
    selection="#26405a",
    accent="#f2b84b",
    on_accent="#1b2531",
    status="#2f6fb0",
    blue="#4d8fd3",  # the logo keeps #3f86cf; text in primary needs 4.5:1
    error="#f28b82",
    green="#7cc98a",
    yellow="#f2b84b",
    purple="#c792ea",
    cyan="#6cc5d0",
)

LIGHT = Tokens(
    canvas="#f5f7fa",
    chrome="#e9eef4",
    editor="#ffffff",
    border="#dde3ea",
    text="#1b2531",
    muted="#6b7a8c",
    selection="#d6e4f3",
    accent="#e0a12e",
    on_accent="#1b2531",
    status="#2f6fb0",
    blue="#2e6eae",
    error="#c4362c",
    green="#2c7a3f",
    yellow="#8a5a00",
    purple="#8a3fb0",
    cyan="#0f7080",
)

CODE_FONT = "Consolas"  # one name only: Flet doesn't take a list

MODES = {"dark": ft.ThemeMode.DARK, "light": ft.ThemeMode.LIGHT, "system": ft.ThemeMode.SYSTEM}


def _luminance(colour: str) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(int(colour[i : i + 2], 16) / 255) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    """WCAG 2.x contrast ratio of two ``#rrggbb`` colours."""
    hi, lo = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def build_theme(t: Tokens) -> ft.Theme:
    flat = ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=4), elevation=0)
    return ft.Theme(
        font_family="Segoe UI",
        visual_density=ft.VisualDensity.COMPACT,
        color_scheme=ft.ColorScheme(
            surface=t.canvas,
            on_surface=t.text,
            on_surface_variant=t.muted,
            surface_container_low=t.chrome,
            surface_container_lowest=t.editor,
            surface_container=t.chrome,
            surface_container_high=t.editor,
            surface_container_highest=t.border,
            outline_variant=t.border,
            outline=t.muted,
            primary=t.blue,
            on_primary="#ffffff",
            secondary=t.accent,
            on_secondary=t.on_accent,
            secondary_container=t.selection,
            on_secondary_container=t.text,
            tertiary=t.status,
            on_tertiary="#ffffff",
            error=t.error,
            # No Material control draws with these four, so they hold the console's colours.
            tertiary_fixed=t.green,
            secondary_fixed=t.yellow,
            primary_fixed=t.purple,
            tertiary_fixed_dim=t.cyan,
        ),
        button_theme=ft.ButtonTheme(style=flat),
        filled_button_theme=ft.FilledButtonTheme(style=flat),
        outlined_button_theme=ft.OutlinedButtonTheme(style=flat),
        text_button_theme=ft.TextButtonTheme(style=flat),
        tab_bar_theme=ft.TabBarTheme(indicator_color=t.accent, divider_color=t.border),
        divider_color=t.border,
        scaffold_bgcolor=t.canvas,
        canvas_color=t.canvas,
        tooltip_theme=ft.TooltipTheme(
            decoration=ft.BoxDecoration(
                bgcolor=t.chrome,
                border=ft.Border.all(1, t.border),
                border_radius=4,
            ),
            text_style=ft.TextStyle(color=t.text, size=12),
        ),
        scrollbar_theme=ft.ScrollbarTheme(thumb_color=t.muted, radius=4, thickness=8),
        dialog_theme=ft.DialogTheme(bgcolor=t.canvas, shape=ft.RoundedRectangleBorder(radius=6)),
    )


def mode_from_saved(value: object) -> ft.ThemeMode:
    """The theme mode for a stored preference; anything unknown means System."""
    return MODES.get(value, ft.ThemeMode.SYSTEM) if isinstance(value, str) else ft.ThemeMode.SYSTEM


def apply_theme(page: ft.Page, mode: ft.ThemeMode) -> None:
    """Install both themes and the mode on the page. The caller updates it."""
    page.theme = build_theme(LIGHT)
    page.dark_theme = build_theme(DARK)
    page.theme_mode = mode


def is_dark(page: ft.Page) -> bool:
    if page.theme_mode == ft.ThemeMode.DARK:
        return True
    if page.theme_mode == ft.ThemeMode.LIGHT:
        return False
    return page.platform_brightness == ft.Brightness.DARK
