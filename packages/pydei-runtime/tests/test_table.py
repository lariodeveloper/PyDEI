import asyncio
import uuid
import weakref
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import Node
from pydei.runtime import dates, numbers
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
    made.control.keys.focus = made.control.list.scroll_to = nothing
    return made


@pytest.fixture(autouse=True)
def brazil(monkeypatch):
    monkeypatch.setattr(dates, "region", lambda: dates.read_region("dd/MM/yyyy", "pt-BR"))
    monkeypatch.setattr(numbers, "separators", lambda: numbers.Separators(",", "."))


def lines(table):
    shown = table.control.list.controls
    return [[c.value for c in line.content.controls if isinstance(c, ft.Text)] for line in shown]


def titles(table):
    """The cells of the header, and the text and the arrow of each."""
    cells = [c for c in table.control.header.content.controls if isinstance(c.content, ft.Row)]
    return [(cell, *cell.content.controls) for cell in cells]


def selected(table):
    return [i for i, line in enumerate(table.control.list.controls) if line.bgcolor]


def tap(table, index):
    asyncio.run(table.control.list.controls[index].on_click(None))


def test_columns_and_rows(table):
    table.rows = (row for row in [["Ana", 30], ("Bia", None), ["Caio"]])
    assert table.rows == (("Ana", 30), ("Bia", None), ("Caio",))
    assert lines(table) == [["Ana", "30"], ["Bia", ""], ["Caio", ""]]
    (name, name_text, _), (age, age_text, _) = titles(table)
    assert (name_text.value, name.expand, name.width) == ("Name", True, None)
    assert (age_text.value, age.expand, age.width) == ("Age", None, 60)
    assert age.content.alignment == ft.MainAxisAlignment.END
    assert table.control.list.controls[0].content.controls[1].text_align == ft.TextAlign.END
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


def test_a_table_that_leaves_the_screen_loses_the_focus(table):
    table.control.keys.on_focus(None)
    assert table_module.with_focus() is table.control
    table.control.will_unmount()  # another form took its place: Flet sends no on_blur
    assert table_module.focused is None
    assert table.control.border.top.color == ft.Colors.OUTLINE_VARIANT


def test_a_hidden_table_does_not_have_the_focus(table):
    around = ft.Column([table.control])
    table.control._parent = weakref.ref(around)
    table.control.keys.on_focus(None)
    assert table_module.with_focus() is table.control
    around.visible = False
    assert table_module.with_focus() is None
    around.visible = True
    assert table_module.with_focus() is table.control
    table.control.keys.on_blur(None)


def test_what_a_debugger_shows(table):
    table.rows = [["Ana", 30]]
    assert {"rows", "selected_index", "checked_rows", "row_color", "columns"} <= set(dir(table))
    assert repr(table).startswith("Table(name='people', columns=(")


def first(table):
    return [line[0] for line in lines(table)]


def sort(table, column):
    asyncio.run(titles(table)[column][0].on_click(None))


def press(table, *keys):
    return [asyncio.run(table.control.press(key)) for key in keys]


def test_the_header_sorts_by_the_value(table):
    events = []

    async def on_select(e):
        events.append(e.data)

    table.control.on_select = on_select
    rows = (("Bia", 10), ("ana", None), ("Caio", 9))
    table.rows = rows
    table.selected_index = 0
    sort(table, 1)
    assert first(table) == ["Caio", "Bia", "ana"]
    assert table.rows == rows and table.selected_index == 0 and selected(table) == [1]
    arrows = [(arrow.visible, arrow.icon) for _, _, arrow in titles(table)]
    assert arrows[0][0] is False and arrows[1] == (True, ft.Icons.ARROW_UPWARD)
    sort(table, 1)
    assert first(table) == ["Bia", "Caio", "ana"]
    assert titles(table)[1][2].icon == ft.Icons.ARROW_DOWNWARD
    tap(table, 1)  # the number of the row is the one in the list of the code
    press(table, "Arrow Down")
    assert events == [2, 1]
    table.rows = [["Davi", 1], *rows]  # new rows keep the order the user chose
    assert first(table) == ["Bia", "Caio", "Davi", "ana"]
    sort(table, 0)
    assert first(table) == ["ana", "Bia", "Caio", "Davi"]
    table.disabled = True
    sort(table, 0)
    assert first(table) == ["ana", "Bia", "Caio", "Davi"]
    table.disabled = False
    table.columns = COLUMNS
    assert first(table) == ["Davi", "Bia", "ana", "Caio"]


def test_the_format_of_a_column(table):
    table.columns = [{"title": "Paid", "format": "number"}, {"title": "Due", "format": "date"}]
    table.rows = [[1234.5, "2026-12-31"]]
    assert lines(table) == [["1.234,50", "31/12/2026"]]


def colors(table):
    return [line.content.controls[-1].color for line in table.control.list.controls]


def test_the_color_of_a_row(table):
    table.rows = [["Ana", 30], ["Bia", 12]]
    limit = 18
    table.row_color = lambda row: "error" if row[1] < limit else None
    assert colors(table) == [None, ft.Colors.ERROR]
    sort(table, 1)
    assert colors(table) == [ft.Colors.ERROR, None]
    limit = 40
    table.rows = table.rows  # asks again, even for equal rows
    assert colors(table) == [ft.Colors.ERROR] * 2
    with pytest.raises(ValueError, match="people.row_color: 'reddish' is not"):
        table.row_color = lambda row: "reddish"
    with pytest.raises(TypeError, match="people.row_color: expected a function"):
        table.row_color = "error"
    assert colors(table) == [ft.Colors.ERROR] * 2
    table.row_color = None
    assert colors(table) == [None] * 2 and table.row_color is None


def checks(table):
    """The icons of the check boxes: the one of the header first."""
    cells = [table.control.header, *table.control.list.controls]
    return [cell.content.controls[0].content.icon for cell in cells]


def test_checking_rows(table):
    ON, OFF, SOME = (
        ft.Icons.CHECK_BOX,
        ft.Icons.CHECK_BOX_OUTLINE_BLANK,
        ft.Icons.INDETERMINATE_CHECK_BOX,
    )
    events = []

    async def on_check(e):
        events.append(e.data)

    def check(line):
        asyncio.run(line.content.controls[0].on_click(None))

    table.rows = [["Bia", 2], ["Ana", 1]]
    with pytest.raises(ValueError, match="people.checked_rows: turn on multi_select"):
        table.checked_rows = [0]
    table.multi_select = True
    table.control.on_check = on_check
    assert checks(table) == [OFF] * 3 and table.checked_rows == ()
    sort(table, 0)
    focused = []

    async def focus():
        focused.append(True)

    table.control.keys.focus = focus
    check(table.control.list.controls[0])
    assert focused  # so that the keys go on from here
    assert table.checked_rows == (1,) and checks(table) == [SOME, ON, OFF]
    assert table.selected_index is None  # it is another thing
    check(table.control.header)
    assert table.checked_rows == (0, 1) and checks(table) == [ON] * 3
    check(table.control.header)
    press(table, " ", "Arrow Down", " ")
    assert events == [(1,), (0, 1), (), (1,)]
    table.checked_rows = [0]
    assert checks(table) == [SOME, OFF, ON] and len(events) == 4  # by code there is no event
    for wrong, kind in ((3, TypeError), (["0"], TypeError), ([True], TypeError), ([2], ValueError)):
        with pytest.raises(kind, match="people.checked_rows"):
            table.checked_rows = wrong
    table.disabled = True
    check(table.control.header)
    check(table.control.list.controls[0])
    assert table.checked_rows == (0,)
    table.rows = table.rows  # they could be other ones
    assert table.checked_rows == () and checks(table) == [OFF] * 3
    table.checked_rows = [0]
    table.multi_select = False
    assert table.checked_rows == () and lines(table) == [["Ana", "1"], ["Bia", "2"]]
    assert press(table, " ") == [False]


def footer(table):
    note, *buttons = table.control.footer.controls
    return note.value, [not button.disabled for button in buttons]


def turn(table, button):
    asyncio.run(table.control.footer.controls[1 + button].on_click(None))


def test_pages(table):
    FIRST, BACK, NEXT, LAST = range(4)
    table.rows = [[f"{i:04}", i] for i in range(1234)]
    assert not table.control.footer.visible and len(lines(table)) == 1234
    table.page_size = 500
    assert table.control.footer.visible and len(lines(table)) == 500
    assert footer(table) == ("1\u2013500 de 1.234", [False, False, True, True])
    turn(table, NEXT)
    assert footer(table) == ("501\u20131.000 de 1.234", [True] * 4)
    turn(table, LAST)
    assert footer(table) == ("1.001\u20131.234 de 1.234", [True, True, False, False])
    turn(table, BACK)
    assert first(table)[0] == "0500"
    sort(table, 1)
    sort(table, 1)
    assert first(table)[0] == "1233"  # of the whole list, from the first page
    table.selected_index = 0
    assert first(table)[-1] == "0000" and selected(table) == [233]
    turn(table, FIRST)
    assert selected(table) == [] and table.selected_index == 0
    table.rows = table.rows[:3]
    assert footer(table) == ("1\u20133 de 3", [False] * 4)
    table.rows = []
    assert footer(table) == ("0", [False] * 4)
    table.page_size = 0
    assert not table.control.footer.visible


def test_the_keys_turn_the_pages(table):
    table.page_size = 2
    table.rows = [[str(i)] for i in range(5)]
    press(table, "Arrow Down", "Arrow Down")
    assert first(table) == ["0", "1"]
    press(table, "Arrow Down")
    assert first(table) == ["2", "3"] and table.selected_index == 2
    press(table, "End")
    assert first(table) == ["4"]
    press(table, "Home")
    assert first(table) == ["0", "1"] and table.selected_index == 0
    turn(table, 3)
    press(table, "Arrow Up")  # back to where the selection is
    assert first(table) == ["0", "1"]


def test_the_checks_stay_in_the_other_pages(table):
    table.multi_select = True
    table.page_size = 2
    table.rows = [[str(i)] for i in range(5)]
    asyncio.run(table.control.header.content.controls[0].on_click(None))
    assert table.checked_rows == (0, 1)  # only the ones in sight
    turn(table, 2)
    assert checks(table) == [ft.Icons.CHECK_BOX_OUTLINE_BLANK] * 3
    asyncio.run(table.control.list.controls[0].content.controls[0].on_click(None))
    turn(table, 0)
    assert table.checked_rows == (0, 1, 2) and checks(table) == [ft.Icons.CHECK_BOX] * 3


def test_columns_that_do_not_fit(table):
    view = table.control

    def resize(width):
        view.across.on_size_change(SimpleNamespace(width=width, height=90))

    resize(180)  # 80 + 16 + 60 + 24
    assert (view.across.scroll, view.sheet.width, view.sheet.expand) == (None, None, True)
    view._offset = 50
    resize(179)
    assert (view.across.scroll, view.sheet.width) == (ft.ScrollMode.ALWAYS, 180)
    assert not view.sheet.expand and view._offset == 0  # Flutter makes the list again
    table.multi_select = True
    assert view.sheet.width == 180 + 36
    table.multi_select = False
    table.columns = [{"title": "Name"}]
    assert view.across.scroll is None and view.sheet.expand
