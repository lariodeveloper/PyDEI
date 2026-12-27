"""The Chart: its data, its axis and what it draws (spec 2026-12-27-support-components)."""

import sys
import uuid
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import flet_charts as fc
import pytest

from pydei.core import Node
from pydei.runtime import chart as charts
from pydei.runtime import dates, numbers
from pydei.runtime.components import COMPONENT_CLASSES
from pydei.runtime.renderer import build_control


@pytest.fixture(autouse=True)
def region(monkeypatch):
    monkeypatch.setattr(charts, "number_text", numbers.number_text)
    monkeypatch.setattr(numbers, "separators", lambda: numbers.Separators(".", ","))
    monkeypatch.setattr(dates, "region", lambda: dates.read_region("yyyy-MM-dd", "en-US"))


def make(**props):
    node = Node(id=str(uuid.uuid4()), type="Chart", name="sales", props=props)
    return COMPONENT_CLASSES["Chart"](node, *build_control(node, []))


def labels(axis):
    return [label.label.value for label in axis.labels]


def drawn(chart):
    return chart.control.plot.content


ROWS = [["Jan", 1200, 800], ["Feb", 1900, 950]]


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ([], ("1", ["0", "1"])),
        ([0], ("1", ["0", "1"])),
        ([4], ("1", ["0", "1", "2", "3", "4"])),
        ([12], ("5", ["0", "5", "10", "15"])),
        ([1900, 800], ("500", ["0", "500", "1,000", "1,500", "2,000"])),
        ([-30, 70], ("20", ["-40", "-20", "0", "20", "40", "60", "80"])),
        ([-3], ("1", ["-3", "-2", "-1", "0"])),
        ([0.3], ("0.1", ["0.0", "0.1", "0.2", "0.3"])),
    ],
)
def test_the_lines_of_the_axis(values, expected):
    step, first, last = charts.scale(values)
    if not values or values == [0]:
        assert (first, last * step) == (0, 1)
        return
    chart = make()
    chart.rows = [["a", v] for v in values]
    assert (step, labels(drawn(chart).left_axis)) == (Decimal(expected[0]), expected[1])


def test_bars():
    chart = make(series=["Income", "Expenses"])
    chart.rows = ROWS
    bars = drawn(chart)
    assert isinstance(bars, fc.BarChart) and labels(bars.bottom_axis) == ["Jan", "Feb"]
    first = bars.groups[0].rods
    assert [rod.to_y for rod in first] == [2.4, 1.6]  # in steps of 500
    assert (bars.min_y, bars.max_y) == (0, 4)
    assert [rod.color for rod in first] == list(charts.COLORS[:2])
    assert first[0].tooltip.text == "Jan\nIncome: 1,200"
    names = chart.control.names
    assert names.visible and [n.controls[1].value for n in names.controls] == ["Income", "Expenses"]
    chart.legend = False
    assert not names.visible


def test_lines():
    chart = make(kind="line", series=["Income", "Expenses"])
    chart.rows = [["Jan", 10, None], ["Feb", 12.5], ["Mar", 11, Decimal("3.1")]]
    first, second = drawn(chart).data_series
    assert [p.x for p in first.points] == [0, 1, 2] and [p.x for p in second.points] == [2]
    assert second.points[0].tooltip.text == "Expenses: 3.10"


def test_a_pie_shows_the_value_of_the_slice_under_the_mouse():
    chart = make(kind="pie")
    chart.rows = [["Rent", 900], ["Food", 80], ["Bus", 20], ["Gas"]]
    pie = drawn(chart)
    titles = lambda: [s.title for s in pie.sections]  # noqa: E731
    assert titles() == ["90%", "8%", "", ""]  # a small one has no room
    names = [n.controls[1].value for n in chart.control.names.controls]
    assert names == ["Rent", "Food", "Bus", "Gas"]
    pie.on_event(SimpleNamespace(section_index=2))
    assert titles() == ["90%", "8%", "20", ""]
    pie.on_event(SimpleNamespace(section_index=-1))
    assert titles() == ["90%", "8%", "", ""]
    chart.rows = [["Rent", 0]]
    assert drawn(chart).sections[0].title == ""


def test_labels_that_do_not_fit_are_left_out():
    chart = make()
    chart.rows = [[f"Day {i}", i] for i in range(1, 32)]
    assert len(labels(drawn(chart).bottom_axis)) < 10
    chart.control.plot.on_size_change(SimpleNamespace(width=3000, height=200))
    assert len(labels(drawn(chart).bottom_axis)) == 31
    chart.control.plot.on_size_change(SimpleNamespace(width=100, height=200))
    assert all(rod.width <= 3 for group in drawn(chart).groups for rod in group.rods)


def test_a_date_and_nothing():
    chart = make(kind="line")
    assert drawn(chart) is None and not chart.control.names.visible
    chart.rows = [[date(2026, 12, 27), 5]]
    assert labels(drawn(chart).bottom_axis) == ["2026-12-27"]
    assert chart.rows == ((date(2026, 12, 27), 5),) and "rows" in dir(chart)
    chart.rows = []
    assert drawn(chart) is None


def test_fewer_series_than_numbers():
    chart = make(series=["Income", "Expenses"])
    chart.rows = ROWS
    chart.series = ["Income"]
    assert [len(group.rods) for group in drawn(chart).groups] == [1, 1]


@pytest.mark.parametrize(
    ("rows", "error", "message"),
    [
        (5, TypeError, "expected a list of rows, got int"),
        (["Jan"], TypeError, "each row must be a list of values, not 'Jan'"),
        ([[]], ValueError, "row 0 is empty"),
        ([["Jan", 1, 2]], ValueError, "row 0 has 2 numbers, for 1 series"),
        ([["Jan", "1"]], TypeError, "expected a number, got '1'"),
        ([["Jan", True]], TypeError, "expected a number, got True"),
        ([["Jan", float("nan")]], ValueError, "nan cannot be drawn"),
    ],
)
def test_rows_that_are_wrong(rows, error, message):
    with pytest.raises(error, match=f"sales.rows: {message}"):
        make().rows = rows


def test_a_pie_has_no_negative_slice():
    message = "sales: a pie cannot show -5, of 'Jan'"
    with pytest.raises(ValueError, match=message):
        make(kind="pie").rows = [["Jan", -5]]
    chart = make()
    chart.rows = [["Jan", -5]]
    with pytest.raises(ValueError, match=message):
        chart.kind = "pie"
    assert chart.kind == "bar" and isinstance(drawn(chart), fc.BarChart)


def test_semantics_label():
    assert make(semantics_label="Sales by month").control.label.label == "Sales by month"


def test_without_the_library(monkeypatch):
    monkeypatch.delitem(sys.modules, "pydei.runtime.chart")
    monkeypatch.setitem(sys.modules, "flet_charts", None)
    with pytest.raises(RuntimeError, match="A Chart needs the flet-charts library"):
        make()


def test_only_a_form_with_a_chart_loads_the_library():
    import subprocess

    code = "import sys, pydei.runtime; assert 'flet_charts' not in sys.modules"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 0
