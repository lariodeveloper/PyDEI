"""The keys of the tree and the palette (spec 2026-12-26-keyboard-designer)."""

import asyncio
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.designer import create_project, ops
from pydei.designer.code import FormMethods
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


# The mark of the events


def marks(tree, index):
    """The icons of a line, but not its arrow."""

    def icons(control):
        if isinstance(control, ft.Icon) and control.tooltip:
            yield control
        for child in [
            getattr(control, "content", None),
            *(getattr(control, "controls", None) or []),
        ]:
            if isinstance(child, ft.Control):
                yield from icons(child)

    return list(icons(tree._lines.controls[index]))


def test_a_component_with_events_has_a_mark(state, tree):
    first = buttons(state)[0]
    assert marks(tree, 2) == []
    state.apply(ops.set_event, first.id, "on_click", "go")
    [icon] = marks(tree, 2)
    assert (icon.icon, icon.tooltip) == (ft.Icons.BOLT, "on_click: go")
    tree.methods = FormMethods(set(), [], False)  # another base class can have it
    tree.refresh()
    assert marks(tree, 2)[0].icon == ft.Icons.BOLT
    tree.methods = FormMethods(set(), [], True)
    tree.refresh()
    [icon] = marks(tree, 2)
    assert icon.icon == ft.Icons.WARNING_AMBER and icon.color == ft.Colors.ERROR
    assert icon.tooltip == "The code has no method go"
    tree.methods = FormMethods({"go"}, ["go"], True)
    tree.refresh()
    assert marks(tree, 2)[0].icon == ft.Icons.BOLT


# Drag


def at(source, y):
    """`source` over a line, with the mouse at `y` from its top."""
    return SimpleNamespace(src=SimpleNamespace(data=source), local_position=ft.Offset(0, y))


def names(parent):
    return [n.name for n in parent.children]


@pytest.mark.parametrize(
    ("line", "y", "place"),
    [
        (2, 2, ("column1", 0, "top")),
        (2, 20, ("column1", 1, "bottom")),
        (4, 20, ("column1", 3, "bottom")),
        (1, 2, ("main_window", 0, "top")),
        (1, 12, ("column1", 3, "all")),
        (1, 20, ("column1", 0, "bottom")),  # it is open: the line below is its first one
        (0, 2, ("main_window", 1, "all")),
        (0, 22, ("main_window", 1, "all")),
    ],
)
def test_where_a_drag_goes(state, tree, line, y, place):
    node = state.visible()[line]
    spot = tree._spot(node.id, at("new:Label", y))
    assert (spot.parent.name, spot.index, spot.side) == place


def test_after_a_closed_container(state, tree):
    column = state.doc.form.children[0]
    state.toggle_collapsed(column.id)
    spot = tree._spot(column.id, at("new:Label", 20))
    assert (spot.parent.name, spot.index) == ("main_window", 1)


def test_a_tabview_takes_only_tabs(state, tree):
    tabs = state.apply(ops.add_component, "TabView", state.doc.form.children[0].id, 0)
    assert tree._spot(tabs.id, at("new:Label", 10)).side == "top"
    assert tree._spot(tabs.id, at(f"move:{tabs.children[0].id}", 12)).side == "all"


def test_drag_to_another_place(state, tree):
    first, second, third = buttons(state)
    tree._drop(third.id, at(f"move:{first.id}", 20))
    assert buttons(state) == [second, third, first] and state.can_undo
    state.select(second.id)
    state.toggle(third.id)
    tree._drop(first.id, at(f"move:{third.id}", 20))  # with all that is selected
    assert buttons(state) == [first, second, third]
    tree._drop(third.id, at("new:Label", 20))
    assert buttons(state)[3].type == "Label" and state.selected == [buttons(state)[3].id]


def test_drop_where_it_was(state, tree):
    column = state.doc.form.children[0]
    errors = []
    state.on_error = errors.append
    before = state.revision
    for source in (column.id, buttons(state)[0].id):
        tree._drop(buttons(state)[0].id if source == column.id else source, at(f"move:{source}", 2))
    assert errors == [] and len(state.doc.form.children) == 1
    tree._drop("gone", at("new:Label", 2))
    tree._drop(column.id, at("move:gone", 12))
    assert errors == [] and state.revision == before


def test_the_place_is_shown(state, tree):
    first, second, _ = buttons(state)
    tree._over(first.id, at("new:Label", 2))
    mark = tree._marks[first.id]
    assert mark.visible and (mark.top, mark.bottom, mark.height) == (0, None, 2)
    tree._over(second.id, at("size:width", 2))  # a handle of the design area
    assert mark.visible
    tree._over(second.id, at("new:Label", 20))
    assert not mark.visible and tree._marks[second.id].top is None
    tree._show(None)
    assert not tree._marks[second.id].visible
