import asyncio
import uuid

import flet as ft
import pytest

from pydei.core import Node
from pydei.runtime import table as table_module
from pydei.runtime.components import Table
from pydei.runtime.renderer import build_control

COLUMNS = [{"title": "Name"}, {"title": "Age", "width": 60, "align": "end"}]


async def nothing(*args, **kwargs):
    pass


@pytest.fixture
def table():
    node = Node(id=str(uuid.uuid4()), type="Table", name="people", props={"columns": COLUMNS})
    made = Table(node, *build_control(node, []))
    made.control.keys.focus = nothing
    return made


def lines(table):
    return [
        [text.value for text in line.content.content.controls]
        for line in table.control.list.controls
    ]


def selected(table):
    return [i for i, line in enumerate(table.control.list.controls) if line.content.bgcolor]


def tap(table, index):
    asyncio.run(table.control.list.controls[index].on_tap(None))


def test_columns_and_rows(table):
    table.rows = (row for row in [["Ana", 30], ("Bia", None), ["Caio"]])
    assert table.rows == (("Ana", 30), ("Bia", None), ("Caio",))
    assert lines(table) == [["Ana", "30"], ["Bia", ""], ["Caio", ""]]
    name, age = table.control.header.content.controls
    assert (name.value, name.expand, name.width) == ("Name", True, None)
    assert (age.value, age.expand, age.width) == ("Age", None, 60)
    assert age.text_align == ft.TextAlign.END
    table.columns = [{"title": "Name"}]
    assert lines(table) == [["Ana"], ["Bia"], ["Caio"]]


def test_wrong_rows(table):
    with pytest.raises(TypeError, match="people.rows: expected a list of rows"):
        table.rows = 3
    with pytest.raises(TypeError, match="people.rows: each row must be a list of values"):
        table.rows = ["Ana"]
    with pytest.raises(ValueError, match="people.rows: row 1 has 3 values, for 2 columns"):
        table.rows = [["Ana", 30], ["Bia", 31, "x"]]
    assert table.rows == ()


def test_equal_rows_are_not_made_again(table):
    table.rows = [["Ana", 30], ["Bia", 31]]
    first, second = table.control.list.controls
    table.rows = [["Ana", 30], ["Bia", 32]]
    assert table.control.list.controls[0] is first and table.control.list.controls[1] is not second


def test_selection_by_code(table):
    assert table.selected_index is None
    table.rows = [["Ana", 30], ["Bia", 31]]
    table.selected_index = 1
    assert (table.selected_index, selected(table)) == (1, [1])
    table.rows = [["Ana", 30], ["Bia", 32]]  # one of them changed
    assert selected(table) == [1]
    table.rows = [["Ana", 30]]
    assert table.selected_index is None and selected(table) == []
    for wrong in (1, -1):
        with pytest.raises(ValueError, match="people.selected_index: there is no row"):
            table.selected_index = wrong
    for wrong in ("0", True):
        with pytest.raises(TypeError):
            table.selected_index = wrong
    table.selected_index = 0
    table.selected_index = None
    assert selected(table) == []


def test_clicks(table):
    events = []

    async def on_select(e):
        events.append(("select", e.data))

    async def on_open(e):
        events.append(("open", e.data))

    table.rows = [["Ana", 30], ["Bia", 31]]
    table.control.on_select, table.control.on_open = on_select, on_open
    tap(table, 1)
    assert events == [("select", 1)] and table.selected_index == 1
    tap(table, 1)
    assert events[1:] == [("open", 1)]
    tap(table, 1)  # a third click starts again
    tap(table, 0)
    assert events[2:] == [("select", 0)]
    table.disabled = True
    tap(table, 1)
    assert table.selected_index == 0


def test_keys(table):
    scrolled = []

    async def scroll_to(offset, duration):
        scrolled.append(offset)

    def press(*keys):
        return [asyncio.run(table.control.press(key)) for key in keys]

    view = table.control
    view.list.scroll_to = scroll_to
    view.set_viewport(100)
    assert press("Arrow Down") == [True] and table.selected_index is None  # no rows
    table.rows = [[str(i)] for i in range(20)]
    press("Arrow Down", "Arrow Down")
    assert table.selected_index == 1 and scrolled == []
    press("Arrow Down")
    assert scrolled == [3 * 36 - 100]
    press("End", "Arrow Down")
    assert table.selected_index == 19 and scrolled[1:] == [20 * 36 - 100]
    press("Page Up", "Home", "Arrow Up")
    assert table.selected_index == 0 and scrolled[-1] == 0
    assert press("Enter", "a", "Escape") == [False] * 3  # nothing opens a row
    opened = []

    async def on_open(e):
        opened.append(e.data)

    view.on_open = on_open
    assert press("Enter") == [True] and opened == [0]


def test_the_table_with_the_focus(table):
    keys = table.control.keys
    keys.on_focus(None)
    assert table_module.focused is table.control
    assert table.control.border.top.color == ft.Colors.PRIMARY
    keys.on_blur(None)
    assert table_module.focused is None
    assert table.control.border.top.color == ft.Colors.OUTLINE_VARIANT


def test_what_a_debugger_shows(table):
    table.rows = [["Ana", 30]]
    assert {"rows", "selected_index", "columns"} <= set(dir(table))
    assert repr(table).startswith("Table(name='people', columns=(")
