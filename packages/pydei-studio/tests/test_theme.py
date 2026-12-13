import dataclasses
import re
from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.studio import theme
from pydei.studio.theme import DARK, LIGHT, apply_theme, build_theme, contrast, mode_from_saved

PAIRS = [
    ("text", "canvas"),
    ("text", "editor"),
    ("text", "chrome"),
    ("text", "selection"),
    ("on_accent", "accent"),
    ("error", "canvas"),
    ("error", "editor"),
    ("blue", "canvas"),  # TextButtons, tab labels and dialog actions draw in primary
    ("blue", "chrome"),
]


@pytest.mark.parametrize("tokens", [DARK, LIGHT], ids=["dark", "light"])
def test_contrast(tokens):
    for fg, bg in PAIRS:
        assert contrast(getattr(tokens, fg), getattr(tokens, bg)) >= 4.5, (fg, bg)
    for bg in ("canvas", "editor", "chrome"):
        assert contrast(tokens.muted, getattr(tokens, bg)) >= 3, ("muted", bg)
    assert contrast("#ffffff", tokens.status) >= 4.5


def test_contrast_known_values():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#777777", "#777777") == pytest.approx(1)


def test_build_theme_maps_tokens():
    theme = build_theme(DARK)
    assert theme.color_scheme.surface == DARK.canvas
    assert theme.color_scheme.secondary == DARK.accent
    assert theme.color_scheme.surface_container_lowest == DARK.editor
    assert theme.font_family == "Segoe UI"
    # menus and dialogs draw on these: unset, they fall back to Material grey
    assert theme.color_scheme.surface_container == DARK.chrome
    assert theme.color_scheme.surface_container_high == DARK.editor


def test_mode_from_saved():
    assert mode_from_saved("dark") == ft.ThemeMode.DARK
    assert mode_from_saved("light") == ft.ThemeMode.LIGHT
    for bad in (None, "", "neon", 3):
        assert mode_from_saved(bad) == ft.ThemeMode.SYSTEM


def test_apply_theme_sets_both():
    page = SimpleNamespace(theme=None, dark_theme=None, theme_mode=None)
    apply_theme(page, ft.ThemeMode.DARK)
    assert page.theme.color_scheme.surface == LIGHT.canvas
    assert page.dark_theme.color_scheme.surface == DARK.canvas
    assert page.theme_mode == ft.ThemeMode.DARK


ROLES = {f.name.upper() for f in dataclasses.fields(ft.ColorScheme)} | {"TRANSPARENT"}
STUDIO = Path(theme.__file__).parent


def test_no_literal_colours_outside_theme():
    for path in STUDIO.glob("*.py"):
        if path.name == "theme.py":
            continue
        text = path.read_text(encoding="utf-8")
        assert not re.search(r'"#[0-9a-fA-F]{6}"', text), path.name
        for name in re.findall(r"ft\.Colors\.([A-Z0-9_]+)", text):
            assert name in ROLES, f"{path.name}: ft.Colors.{name}"
