"""Selection with the mouse and the menu of the components (spec 2026-12-25-copy-paste)."""

import asyncio
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.designer import create_project, ops
from pydei.studio.component_menu import ComponentMenu, press_key
from pydei.studio.design_area import build_design_area
from pydei.studio.environment import find_runtime_dir
from pydei.studio.keys import held_keys
from pydei.studio.state import StudioState
from pydei.studio.tree import Tree


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    s = StudioState(project)
    s.open_form(project.main_form)
    for index in range(3):
        s.apply(ops.add_component, "Button", s.doc.form.children[0].id, index)
    s.save()
    return s


def buttons(state):
    return state.doc.form.children[0].children


def walk(control):
    yield control
    for child in [getattr(control, "content", None), *(getattr(control, "controls", None) or [])]:
        if isinstance(child, ft.Control):
            yield from walk(child)


@pytest.fixture
def held(monkeypatch):
    """The keys held during the clicks: (ctrl, shift)."""
    keys = [False, False]
    for module in ("design_area", "tree"):
        monkeypatch.setattr(f"pydei.studio.{module}.held_keys", lambda: tuple(keys))
    return keys


def lines(tree):
    return [c for c in walk(tree) if isinstance(c, ft.GestureDetector)]


def test_select_in_the_tree(state, held):
    tree = Tree(state, None).control
    ids = [b.id for b in buttons(state)]
    lines(tree)[2].on_tap(None)
    assert state.selected == ids[:1]
    held[1] = True
    lines(tree)[4].on_tap(None)
    assert state.selected == ids
    held[:] = [True, False]
    lines(tree)[3].on_tap(None)
    assert state.selected == [ids[0], ids[2]]
    marked = [bool(line.content.bgcolor) for line in lines(tree)]
    assert marked == [False, False, True, False, True]


@pytest.mark.parametrize("key", [0, 1])
def test_select_in_the_design_area(state, held, key):
    async def opened(*args):
        raise AssertionError("two clicks with a key held are not a double click")

    area = build_design_area(state, opened)

    def click(index):
        node_id = buttons(state)[index].id
        drag = next(c for c in walk(area) if getattr(c, "data", None) == f"move:{node_id}")
        asyncio.run(drag.content.on_tap(None))

    click(0)
    held[key] = True
    click(2)
    assert state.selected == [buttons(state)[0].id, buttons(state)[2].id]
    click(2)
    assert state.selected == [buttons(state)[0].id]


def drop(area, node_id, on, after):
    """Drop a component before or after the one with the id `on`, both 20 pixels high."""
    frame = next(c for c in walk(area) if getattr(c, "data", None) == f"move:{on}")
    target = frame.content.content
    target.content.on_size_change(SimpleNamespace(width=90, height=20))
    src = SimpleNamespace(data=f"move:{node_id}")
    point = ft.Offset(1, 15 if after else 5)
    target.on_accept(SimpleNamespace(src=src, local_position=point))


def test_drag_one_of_the_selected(state, monkeypatch):
    area = build_design_area(state, None)
    first, second, third = buttons(state)
    state.select(third.id)
    state.toggle(first.id)
    drop(area, third.id, second.id, True)
    assert [b.name for b in buttons(state)] == ["button2", "button1", "button3"]
    drop(area, second.id, third.id, True)  # not selected: it goes alone
    assert [b.name for b in buttons(state)] == ["button1", "button3", "button2"]
    state.undo()
    state.undo()
    assert not state.dirty


def open_menu(state, node):
    """Right click on a component. Returns the items by text."""
    menu = ComponentMenu(state, ft.Text())
    opened = []

    async def show(**position):
        opened.append(position)

    object.__setattr__(menu.control, "open", show)
    object.__setattr__(menu.control, "update", lambda: None)
    asyncio.run(menu.open(node.id, global_position=ft.Offset(1, 2)))
    assert opened == [{"global_position": ft.Offset(1, 2)}]
    return {i.data: i for i in menu.control.items if i.data}


def test_menu_selects_what_was_clicked(state):
    first, second, third = buttons(state)
    state.select(first.id)
    state.toggle(second.id)
    open_menu(state, second)
    assert state.selected == [first.id, second.id]
    open_menu(state, third)
    assert state.selected == [third.id]


def test_menu_items(state):
    first, second, _ = buttons(state)
    items = open_menu(state, first)
    assert list(items) == [
        "cut",
        "copy",
        "paste",
        "duplicate",
        "delete",
        "Column",
        "Row",
        "Grid",
        "Stack",
        "TabView",
    ]
    assert [name for name, item in items.items() if item.disabled] == ["paste"]
    items["copy"].on_click(None)
    assert not open_menu(state, first)["paste"].disabled
    items["Row"].on_click(None)
    row = buttons(state)[0]
    assert row.type == "Row" and state.selected == [row.id]
    state.toggle(second.id)
    state.toggle(row.children[0].id)
    assert not open_menu(state, second)["Row"].disabled  # button1 is inside the row, also selected
    state.toggle(row.id)
    items = open_menu(state, second)
    assert items["Row"].disabled and items["Column"].disabled


def test_menu_of_a_tab_view(state):
    state.add("TabView")
    view = state.doc.form.children[-1]
    open_menu(state, view)["add_tab"].on_click(None)
    assert [t.props["label"] for t in view.children] == ["Tab 1", "Tab 2", "Tab 3"]
    items = open_menu(state, view.children[0])
    assert items["Column"].disabled  # it can only be in a TabView
    items["add_tab"].on_click(None)
    assert [t.name for t in view.children] == ["tab1", "tab4", "tab2", "tab3"]
    assert "add_tab" not in open_menu(state, buttons(state)[0])


def test_menu_of_the_form(state):
    state.typing = True  # a field of the Inspector still has the focus
    open_menu(state, buttons(state)[0])["cut"].on_click(None)
    assert len(buttons(state)) == 2
    items = open_menu(state, state.doc.form)
    assert [name for name, item in items.items() if not item.disabled] == ["paste"]


def test_keys_are_for_the_text_while_typing(state):
    state.select(buttons(state)[0].id)
    state.typing = True
    for key in ("Delete", "X", "D"):
        press_key(state, key, True)
    assert len(buttons(state)) == 3
    state.typing = False
    press_key(state, "d", False)
    assert len(buttons(state)) == 3
    press_key(state, "D", True)
    assert len(buttons(state)) == 4
    press_key(state, "Delete", False)
    assert len(buttons(state)) == 3


def test_held_keys():
    assert all(type(key) is bool for key in held_keys())


def test_a_root_does_not_wrap(state):
    menu = ComponentMenu(state, ft.Text())
    state.select(buttons(state)[0].id)
    assert not {"Form", "Dialog", "Tab"} & {item.data for item in menu._items()}


def test_menu_of_the_menus(state):
    state.add("MenuBar")
    [bar, column] = state.doc.form.children
    [menu] = bar.children

    def added(node):
        return [name for name in open_menu(state, node) if name and name.startswith("add_")]

    assert added(bar) == ["add_menu"]
    assert state.can_wrap is False  # a menu is only in a menu
    items = ["add_menuitem", "add_submenu", "add_separator"]
    assert added(menu) == added(menu.children[0]) == items
    open_menu(state, bar)["add_menu"].on_click(None)
    assert [m.name for m in bar.children] == ["menu1", "menu2"]
    open_menu(state, menu)["add_submenu"].on_click(None)
    open_menu(state, menu.children[0])["add_separator"].on_click(None)
    assert [n.type for n in menu.children] == ["MenuItem", "Separator", "Menu"]


def test_menu_of_a_tool_bar(state):
    state.select(buttons(state)[0].id)
    state.add("ToolBar")
    [bar, column] = state.doc.form.children
    open_menu(state, bar)["add_button"].on_click(None)
    open_menu(state, bar.children[0])["add_separator"].on_click(None)
    assert [n.type for n in bar.children] == ["Button", "Separator"]
    state.select(None)
    assert state.can_add == ()
