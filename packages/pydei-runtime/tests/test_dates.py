"""The DatePicker (spec 2026-12-27-date-picker)."""

import asyncio
import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import FormDocument, Node, save_form
from pydei.runtime import Form, date_field, dates, dialog, renderer, typed_field
from pydei.runtime.components import COMPONENT_CLASSES
from pydei.runtime.dates import calendar, chosen_date, date_text, parse_date, read_region
from pydei.runtime.renderer import build_control

BRAZIL = read_region("dd/MM/yyyy", "pt-BR")
USA = read_region("M/d/yyyy", "en-US")


@pytest.fixture(autouse=True)
def brazil(monkeypatch):
    for module in (dates, date_field, renderer):
        monkeypatch.setattr(module, "region", lambda: BRAZIL)
    monkeypatch.setattr(date_field, "open_calendar", None)


@pytest.mark.parametrize(
    ("pattern", "language", "hint"),
    [
        ("dd/MM/yyyy", "pt-BR", "dd/mm/aaaa"),
        ("M/d/yyyy", "en-US", "mm/dd/yyyy"),
        ("dd.MM.yyyy", "de-DE", "tt.mm.jjjj"),
        ("yyyy-MM-dd", "sv-SE", "yyyy-mm-dd"),
        ("yyyy. MM. dd.", "ko-KR", "yyyy.mm.dd"),
        ("ddd, d-MMM-yy", "en-IN", "dd-mm-yyyy"),
        ("d.M.yyyy 'dMy.'", "bg-BG", "dd.mm.yyyy"),
        ("d MMMM yyyy", "en-GB", "dd/mm/yyyy"),
        ("MM/yyyy", "en-GB", "yyyy-mm-dd"),  # not a whole date
        ("", "", "yyyy-mm-dd"),
    ],
)
def test_format_of_windows(pattern, language, hint):
    assert read_region(pattern, language).hint == hint


def test_locale():
    assert BRAZIL.locale == ft.Locale("pt", "BR")
    assert read_region("", "zh-Hans-CN").locale == ft.Locale("zh", "CN", "Hans")
    assert read_region("", "eo").locale == ft.Locale("eo")


def test_the_region_of_this_computer():
    assert sorted(dates.region().order) == ["d", "m", "y"]


@pytest.mark.parametrize(
    "text",
    ["31/12/2026", " 31/12/26 ", "31122026", "311226", "31.12.2026", "31 12 2026", "2026-12-31"],
)
def test_ways_to_type_a_date(text):
    assert parse_date(text) == date(2026, 12, 31)


@pytest.mark.parametrize(
    "text",
    ["", "x", "31/02/2026", "31/12", "12/31/2026", "31/12/6", "31/12/20266", "3112", "0/1/2026"]
    + ["-31/12/2026", "31/12/0000", "31a12a2026", "\u0663\u0661/12/2026", "1/1/1/2026"],
)
def test_what_is_not_a_date(text):
    assert parse_date(text) is None


def test_other_orders(monkeypatch):
    monkeypatch.setattr(dates, "region", lambda: USA)
    assert parse_date("12/31/2026") == parse_date("12312026") == date(2026, 12, 31)
    assert date_text(date(2026, 1, 2)) == "01/02/2026"
    monkeypatch.setattr(dates, "region", lambda: read_region("yyyy/MM/dd", "ja-JP"))
    assert parse_date("20261231") == parse_date("26/12/31") == date(2026, 12, 31)


def test_two_digits_of_the_year():
    assert (parse_date("1/1/49").year, parse_date("1/1/50").year) == (2049, 1950)


def test_calendar():
    picker = calendar(date(1850, 1, 1), None, None)
    assert (picker.value, picker.first_date) == (date(1850, 1, 1), date(1850, 1, 1))
    assert calendar(None, None, date(2000, 1, 1)).value == date(2000, 1, 1)
    assert calendar(None, None, None).value == date.today()
    assert calendar(None, date(2026, 2, 1), date(2026, 1, 1)) is None


def test_the_day_is_the_one_of_this_computer():
    midnight = datetime(2026, 12, 6).astimezone().astimezone(UTC)
    assert chosen_date(SimpleNamespace(value=midnight)) == date(2026, 12, 6)
    assert chosen_date(SimpleNamespace(value=date(2026, 12, 6))) == date(2026, 12, 6)


def make(**props):
    node = Node(id=str(uuid.uuid4()), type="DatePicker", name="due", props=props)
    return COMPONENT_CLASSES["DatePicker"](node, *build_control(node, []))


def test_dates_in_the_code():
    due = make(value="2026-12-31", min_date="2026-01-01")
    assert (due.value, due.min_date, due.max_date) == (date(2026, 12, 31), date(2026, 1, 1), None)
    assert due.control.value == "31/12/2026" and due.control.hint_text == "dd/mm/aaaa"
    due.value = datetime(2026, 5, 6, 23, 59)
    assert due.value == date(2026, 5, 6) and due.control.value == "06/05/2026"
    with pytest.raises(ValueError, match="due.value: 2025-01-01 is before the min_date"):
        due.value = date(2025, 1, 1)
    with pytest.raises(TypeError, match=r"due.value: expected a datetime\.date, got str"):
        due.value = "2026-12-31"
    due.max_date = date(2026, 12, 31)
    assert repr(due) == (
        "DatePicker(name='due', value=datetime.date(2026, 5, 6), "
        "min_date=datetime.date(2026, 1, 1), max_date=datetime.date(2026, 12, 31))"
    )
    due.value = None
    assert due.value is None and due.valid and due.control.value == ""
    assert "valid" in dir(due)
    with pytest.raises(AttributeError):
        due.valid = True


def test_what_the_user_typed():
    due = make(min_date="2026-01-01", max_date="2026-12-31")
    due.control.value = "1/2/26"
    assert due.value == date(2026, 2, 1) and due.valid  # before the field loses the focus
    for text, error in (
        ("31/02/2026", "dd/mm/aaaa"),
        ("31/12/2025", "\u2265 01/01/2026"),
        ("01/01/2027", "\u2264 31/12/2026"),
    ):
        due.control.value = text
        assert due.value is None and not due.valid
        due.control.settle()
        assert (due.control.value, due.control.error) == (text, error)
    due.max_date = date(2027, 12, 31)  # now it fits
    assert due.value == date(2027, 1, 1) and due.control.error is None
    due.control.value = " "
    due.control.settle()
    assert due.valid and due.control.error is None


def test_the_button_follows_the_field():
    due = make(read_only=True)
    button = due.control.suffix_icon
    assert button.disabled and button.tooltip == "Calend\u00e1rio"
    due.read_only = False
    assert not button.disabled
    due.disabled = True
    assert button.disabled and due.control.disabled
    due.hint = "When"
    assert due.control.hint_text == "When"


class Page:
    def show_dialog(self, picker) -> None:
        self.picker = picker

    def update(self, control) -> None:
        pass


@pytest.fixture
def form(tmp_path, monkeypatch):
    """A form with a DatePicker and a default button; `form.calls` has what happened."""
    monkeypatch.setattr("inspect.getfile", lambda cls: str(tmp_path / "x.py"))

    def child(kind, name, events, **props):
        return Node(id=str(uuid.uuid4()), type=kind, name=name, props=props, events=events)

    events = {"on_change": "changed", "on_blur": "left"}
    children = [
        child("DatePicker", "due", events),
        child("Button", "ok", {"on_click": "clicked"}, default=True),
        child("Button", "no", {"on_click": "cancelled"}, cancel=True),
    ]
    root = Node(id=str(uuid.uuid4()), type="Form", name="main", children=children)
    save_form(FormDocument(schema_version=1, form=root), tmp_path / "main.pydeiform")
    calls = []

    class Main(Form):
        __pydeiform__ = "main.pydeiform"

        async def changed(self, event):
            calls.append(self.due.value)

        async def left(self, event):
            calls.append("left")

        async def clicked(self, event):
            calls.append("ok")

        async def cancelled(self, event):
            calls.append("no")

    form = Main()
    form.calls = calls
    page = Page()
    monkeypatch.setattr(date_field.DateField, "page", page)
    monkeypatch.setattr(typed_field, "request_update", lambda control: None)

    async def focus(self):
        calls.append("focus")

    monkeypatch.setattr(date_field.DateField, "focus", focus)
    form.shown = page
    return form


def test_events(form):
    field, calls = form.due.control, form.calls

    async def scenario():
        await field.on_blur(None)
        assert calls == ["left"]  # it did not change
        field.value = "311226"
        await field.on_blur(None)
        assert calls[1:] == [date(2026, 12, 31), "left"] and field.value == "31/12/2026"
        calls.clear()
        form.due.value = date(2026, 1, 1)  # the code does not call its own event
        await field.on_blur(None)
        assert calls == ["left"]
        calls.clear()
        field.value = "2/1/2026"
        await field.on_submit(None)
        assert calls == [date(2026, 1, 2), "ok"]
        calls.clear()
        field.value = "nothing"
        await field.on_submit(None)
        assert calls == [None]  # no click with an invalid date
        form.due.value = None
        await field.on_submit(None)
        assert calls == [None, "ok"]

    asyncio.run(scenario())


def test_choosing_in_the_calendar(form):
    field, calls = form.due.control, form.calls

    async def scenario():
        await field.suffix_icon.on_click(None)
        picker = form.shown.picker
        await field.suffix_icon.on_click(None)
        assert form.shown.picker is picker  # one at a time
        escape = SimpleNamespace(key="Escape", ctrl=False, alt=False, shift=False)
        await dialog.on_key(escape, form)
        assert calls == []  # the Esc is for the calendar
        picker.on_dismiss(None)
        await dialog.on_key(escape, form)
        assert calls == ["no"]
        calls.clear()
        await field.suffix_icon.on_click(None)
        picker = form.shown.picker
        picker.value = datetime(2026, 12, 6).astimezone(UTC)
        await picker.on_change(None)
        assert calls == [date(2026, 12, 6), "focus"] and field.value == "06/12/2026"
        assert date_field.open_calendar is None

    asyncio.run(scenario())
