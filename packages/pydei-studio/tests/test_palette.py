"""Component library of the designer (spec 2026-12-24-component-library)."""

from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import REGISTRY
from pydei.studio.palette import Palette, component_icon

LAYOUTS = ["Column", "Row", "Grid", "Stack", "FormView", "TabView"]
ALL = LAYOUTS + ["Label", "Button", "TextField", "TextArea", "CheckBox", "Select"]
ALL += ["RadioGroup"]
ALL += ["DatePicker", "NumberField", "Image", "Table", "ProgressBar", "Chart"]
MENUS = ["MenuBar", "ToolBar", "StatusBar", "ContextMenu"]
ALL += MENUS


@pytest.fixture
def palette():
    return Palette(SimpleNamespace(typing=False))


def search(palette, text):
    palette.search.value = text
    palette.search.on_change(None)


def test_shows_every_component_but_the_parts(palette):
    hidden = ("Form", "Dialog", "Tab", "Menu", "MenuItem", "Separator")
    assert palette.shown == ALL == [t for t in REGISTRY if t not in hidden]


def test_every_component_has_its_own_icon():
    assert len({component_icon(t) for t in REGISTRY}) == len(REGISTRY)


def test_unknown_component_has_a_generic_icon():
    assert component_icon("Whatever") == ft.Icons.WIDGETS_OUTLINED


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("BUT", ["Button"]),
        (" field ", ["TextField", "NumberField"]),
        ("layout", LAYOUTS),
        ("menu", MENUS),
        ("  ", ALL),
        ("nothing", []),
    ],
)
def test_search_by_component_or_category(palette, text, found):
    search(palette, text)
    assert palette.shown == found


def test_toggle_collapses_a_category(palette):
    palette.toggle("Layouts")
    assert palette.shown == ALL[6:]
    palette.toggle("Layouts")
    assert palette.shown == ALL


def test_search_opens_collapsed_categories(palette):
    palette.toggle("Layouts")
    search(palette, "row")
    assert palette.shown == ["Row"]
    search(palette, "")
    assert "Row" not in palette.shown  # collapsed again


def test_focus_on_the_search_is_typing(palette):
    palette.search.on_focus(None)
    assert palette.state.typing
    palette.search.on_blur(None)
    assert not palette.state.typing


def test_escape_clears_only_a_focused_search(palette):
    search(palette, "row")
    palette.clear_search()
    assert palette.shown == ["Row"]
    palette.search.on_focus(None)
    palette.clear_search()
    assert palette.shown == ALL
    assert palette.search.value == ""
