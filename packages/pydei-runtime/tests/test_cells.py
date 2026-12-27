"""How a Table shows and orders its values (spec 2026-12-27-table-list)."""

from datetime import date, datetime
from decimal import Decimal

import pytest

from pydei.runtime import dates, numbers
from pydei.runtime.cells import cell_text, in_order


@pytest.fixture(autouse=True)
def brazil(monkeypatch):
    monkeypatch.setattr(dates, "region", lambda: dates.read_region("dd/MM/yyyy", "pt-BR"))
    monkeypatch.setattr(numbers, "separators", lambda: numbers.Separators(",", "."))


@pytest.mark.parametrize(
    ("value", "column", "text"),
    [
        (None, {}, ""),
        (3, {}, "3"),
        (1234.5, {"format": "text"}, "1234.5"),
        (1234.5, {"format": "number"}, "1.234,50"),
        (Decimal("-0.005"), {"format": "number"}, "-0,01"),
        ("1234.5", {"format": "number", "decimals": 0}, "1.235"),
        (7, {"format": "number", "decimals": None}, "7,00"),
        (None, {"format": "number"}, ""),
        ("", {"format": "date"}, ""),
        (date(2026, 12, 31), {"format": "date"}, "31/12/2026"),
        (datetime(2026, 12, 31, 10, 30), {"format": "date"}, "31/12/2026"),
        ("2026-12-31", {"format": "date"}, "31/12/2026"),
        ("2026-12-31 10:30:00", {"format": "date"}, "31/12/2026"),
        # What does not fit the format is shown as it came.
        ("soon", {"format": "date"}, "soon"),
        (20261231, {"format": "date"}, "20261231"),
        ("much", {"format": "number"}, "much"),
        (True, {"format": "number"}, "True"),
        (float("nan"), {"format": "number"}, "nan"),
        ("sNaN", {"format": "number"}, "sNaN"),
    ],
)
def test_the_text_of_a_value(value, column, text):
    assert cell_text(value, column) == text


@pytest.mark.parametrize(
    ("values", "kind", "ordered"),
    [
        ([10, 9, None, 9.5, Decimal(1)], None, [Decimal(1), 9, 9.5, 10, None]),
        (["10", "9", ""], "number", ["9", "10", ""]),
        (["10", "9"], None, ["10", "9"]),
        (["Zé", "árvore", "Bia", None, "ana"], None, ["ana", "árvore", "Bia", "Zé", None]),
        (
            [date(2027, 1, 1), "2026-12-31", datetime(2026, 12, 31, 8)],
            "date",
            ["2026-12-31", datetime(2026, 12, 31, 8), date(2027, 1, 1)],
        ),
        (["b", 2, float("nan"), date(2026, 1, 1)], None, [2, date(2026, 1, 1), "b", "nan"]),
    ],
)
def test_the_order_is_the_one_of_the_values(values, kind, ordered):
    def seen(places):
        found = [values[i] for i in places]
        return ["nan" if value != value else value for value in found]

    column = {"format": kind}
    assert seen(in_order(values, column, False)) == ordered
    empty = [value for value in ordered if value in (None, "")]
    full = ordered[: len(ordered) - len(empty)]
    assert seen(in_order(values, column, True)) == full[::-1] + empty  # the empty ones stay last


def test_equal_values_keep_their_order():
    assert in_order([1, 0, 1], {}, False) == [1, 0, 2]
    assert in_order([1, 0, 1], {}, True) == [0, 2, 1]
