"""The keys of the tree and the palette (spec 2026-12-26-keyboard-designer)."""

import asyncio
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.designer import create_project, ops
from pydei.studio.environment import find_runtime_dir
from pydei.studio.palette import Palette
from pydei.studio.state import StudioState
from pydei.studio.tree import Tree


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    s = StudioState(project)
    s.open_form(project.main_form)
    for index in range(3):
        s.apply(ops.add_component, "Button", s.doc.form.children[0].id, index)
    return s


@pytest.fixture
def tree(state):
    """A tree with the focus, whose tasks run at once."""
    t = Tree(state, None)
    t.ran = []
    t._run = lambda action, *args, **kwargs: t.ran.append((action.__name__, args, kwargs))
    t._keys.on_focus(None)
    return t


def key(name, **held):
    return SimpleNamespace(key=name, **{"alt": False, "shift": False, "ctrl": False, **held})


def buttons(state):
    return state.doc.form.children[0].children


def test_only_with_the_focus(state, tree):
    first = buttons(state)[0]
    state.select(first.id)
    tree._keys.on_blur(None)
    assert not tree.press(key("Arrow Down")) and state.selected == [first.id]
    tree._keys.on_focus(None)
    assert tree.press(key("Arrow Down")) and state.selected == [buttons(state)[1].id]
    assert not tree.press(key("Delete")) and not tree.press(key("F10"))


def test_move_and_extend(state, tree):
    first, second, third = buttons(state)
    state.select(first.id)
    tree.press(key("Arrow Down", alt=True))
    assert buttons(state) == [second, first, third]
    tree.press(key("Arrow Down", shift=True))
    assert state.selected == [first.id, third.id]
    assert tree.ran[-1][1] == ("2 components",)


def test_enter_opens_the_event_and_keeps_the_focus(state, tree):
    state.select(buttons(state)[0].id)
    assert tree.press(key("Enter"))
    assert [name for name, *_ in tree.ran] == ["open_default_event", "focus"]


@pytest.mark.parametrize("pressed", [key("Context Menu"), key("F10", shift=True)])
def test_menu_key(state, tree, pressed):
    node = buttons(state)[0]
    state.select(node.id)
    tree.press(pressed)
    name, args, kwargs = tree.ran[-1]
    assert (name, args) == ("open", (node.id,)) and kwargs["local_position"].y == 72


def test_no_form(state, tree):
    state.close_form()
    assert not any(tree.press(key(k)) for k in ("Enter", "Arrow Down", "Context Menu"))


def test_the_selected_line_is_in_sight(state, tree):
    tree._on_size(SimpleNamespace(height=60))  # two lines and a half
    state.select(buttons(state)[2].id)  # the fifth
    assert tree.ran == [("scroll_to", (), {"offset": 60, "duration": 0})]
    state.select(buttons(state)[1].id)
    assert len(tree.ran) == 1  # it already is
    state.select(state.doc.form.id)
    assert tree.ran[-1][2]["offset"] == 0


def test_lines_tell_what_they_are(state, tree):
    column = state.doc.form.children[0]
    state.select(column.id)
    form, line, button, *_ = tree._lines.controls
    assert (line.selected, line.expanded) == (True, True)
    assert form.expanded is None and button.expanded is None
    state.toggle_collapsed(column.id)
    assert [c.expanded for c in tree._lines.controls] == [None, False]


# Palette


@pytest.fixture
def clock(monkeypatch):
    now = [10.0]
    monkeypatch.setattr("pydei.studio.palette.monotonic", lambda: now[0])
    monkeypatch.setattr("pydei.studio.clicks.time.monotonic", lambda: now[0])
    return now


def card(palette, type_name):
    row = next(c for c in palette._list.controls if isinstance(c, ft.Row))
    drags = {c.content.data: c for c in row.controls if c.content is not None}
    return drags[f"new:{type_name}"]


def test_enter_on_a_card_adds_it(state, clock):
    palette = Palette(state)
    click = card(palette, "Row").content.content.content.on_click
    click(None)  # one mouse click only
    assert not state.selected
    clock[0] += 1
    palette.key_pressed()
    click(None)
    added = ops.find_node(state.doc, state.selected_id)
    assert added.type == "Row"
    click(None)  # the key was already used
    assert state.selected == [added.id] and added.children == []


def test_enter_elsewhere_and_then_a_click_adds_nothing(state, clock):
    palette = Palette(state)
    palette.key_pressed()
    clock[0] += 1
    card(palette, "Row").content.content.content.on_click(None)
    assert not state.selected


def test_double_click_on_a_card_adds_it(state, clock):
    palette = Palette(state)
    click = card(palette, "Row").content.content.content.on_click
    click(None)
    clock[0] += 0.2
    click(None)
    assert ops.find_node(state.doc, state.selected_id).type == "Row"


def test_enter_in_the_search_adds_the_first(state, monkeypatch):
    palette = Palette(state)

    async def focus():
        pass

    object.__setattr__(palette.search, "focus", focus)
    asyncio.run(palette.search.on_submit(None))
    assert not state.selected  # nothing was searched
    palette.search.value = "text"
    palette.search.on_change(None)
    asyncio.run(palette.search.on_submit(None))
    assert ops.find_node(state.doc, state.selected_id).type == "TextField"
