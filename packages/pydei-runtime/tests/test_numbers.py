"""The NumberField (spec 2026-12-27-number-field)."""

import asyncio
import re
import uuid
from decimal import Decimal

import pytest

from pydei.core import FormDocument, Node, save_form
from pydei.runtime import Form, number_edit, numbers, typed_field
from pydei.runtime.components import COMPONENT_CLASSES
from pydei.runtime.numbers import Separators, number_text, parse_number, read_separators, rounded
from pydei.runtime.renderer import build_control

BRAZIL = Separators(",", ".")
USA = Separators(".", ",")
FRANCE = Separators(",", "\u202f")


@pytest.fixture(autouse=True)
def brazil(monkeypatch):
    monkeypatch.setattr(numbers, "separators", lambda: BRAZIL)
    monkeypatch.setattr(number_edit, "separators", lambda: BRAZIL)


@pytest.mark.parametrize(
    ("found", "expected"),
    [
        ((",", "."), BRAZIL),
        ((".", ""), Separators(".", "")),
        ((",", ","), Separators(",", "")),  # they could not be told apart
        (("", ","), Separators(".", ",")),
        (("", "."), Separators(".", "")),
    ],
)
def test_separators_of_windows(found, expected):
    assert read_separators(*found) == expected


def test_the_separators_of_this_computer():
    assert number_text(Decimal("1.5"), 1).startswith("1")


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("1234,5", "1234.50"),
        ("1.234,56", "1234.56"),
        (" 1.234.567 ", "1234567.00"),
        ("1234567,8", "1234567.80"),
        (",5", "0.50"),
        ("5,", "5.00"),
        ("-1,5", "-1.50"),
        ("- 1", None),
        ("-0", "0.00"),
        ("12.50", None),  # 12.50 or 1250? The field does not guess
        ("1.23,45", None),
        ("12345.678", None),
        (".123", None),
        ("1,234", None),  # more places than the field has
        ("1,2,3", None),
        ("", None),
        ("-", None),
        (",", None),
        ("1e3", None),
        ("\u0663", None),
    ],
)
def test_what_is_typed(text, value):
    found = parse_number(text, 2)
    assert str(found) == str(value)


def test_no_decimals():
    assert str(parse_number("1.500", 0)) == "1500"
    assert parse_number("1,0", 0) is None
    assert parse_number("1,", 0) is None
    assert number_text(Decimal("1234.5"), 0) == "1.235"


def test_other_countries(monkeypatch):
    monkeypatch.setattr(numbers, "separators", lambda: USA)
    assert str(parse_number("1,234.5", 2)) == "1234.50"
    assert number_text(Decimal("-1234.5"), 2) == "-1,234.50"
    monkeypatch.setattr(numbers, "separators", lambda: FRANCE)
    assert number_text(Decimal(1234), 2) == "1\u202f234,00"
    for space in " \u00a0\u202f":  # the keyboard has only the first one
        assert parse_number(f"1{space}234,5", 2) == Decimal("1234.5")
    monkeypatch.setattr(numbers, "separators", lambda: Separators(".", ""))
    assert number_text(Decimal(1234), 1) == "1234.0" and parse_number("1,234", 2) is None


def test_rounding():
    assert [str(rounded(Decimal(n), 2)) for n in ("1.005", "-1.005", "1.0049", "-0.001")] == [
        "1.01",
        "-1.01",
        "1.00",
        "0.00",
    ]
    big = "1" * 40
    assert number_text(parse_number(big + ",25", 2), 2, thousands=False) == big + ",25"


def make(**props):
    node = Node(id=str(uuid.uuid4()), type="NumberField", name="price", props=props)
    return COMPONENT_CLASSES["NumberField"](node, *build_control(node, []))


def test_numbers_in_the_code():
    price = make(value="1234.5", min_value="0", prefix="R$ ", suffix=" kg")
    assert (price.value, price.min_value, price.max_value) == (Decimal("1234.5"), Decimal(0), None)
    assert str(price.value) == "1234.50" and price.control.value == "1.234,50"
    assert price.control.prefix == "R$ " and price.control.suffix == " kg"
    price.value = 0.1 + 0.2
    assert price.value == Decimal("0.30")
    price.value = 7
    assert price.value == 7 and price.control.value == "7,00"
    price.value = Decimal(10) / 3
    assert str(price.value) == "3.33"
    with pytest.raises(ValueError, match="price.value: -1.00 is less than the min_value, 0"):
        price.value = -1
    price.max_value = Decimal("99.99")
    for wrong in ("7", True, [1]):
        kind = type(wrong).__name__
        with pytest.raises(TypeError, match=f"price.value: expected a number, got {kind}"):
            price.value = wrong
    for wrong in (float("nan"), Decimal("Infinity"), Decimal("1e5000")):
        with pytest.raises(ValueError, match="price.value: .* is not a number the field can show"):
            price.value = wrong
    assert "value=Decimal('3.33')" in repr(price)
    price.value = None
    assert price.value is None and price.valid and price.control.value == ""
    assert "valid" in dir(price)


def test_what_the_user_typed():
    price = make(min_value="0", max_value="1000")
    price.control.value = "12,5"
    assert price.value == Decimal("12.5") and price.valid  # before the field loses the focus
    for text, error in (
        ("12.50", "1.234,56"),
        ("-1", "\u2265 0,00"),
        ("1000,01", "\u2264 1.000,00"),
    ):
        price.control.value = text
        assert price.value is None and not price.valid
        price.control.settle()
        assert price.control.error == error
    price.max_value = 2000  # now it fits
    assert price.value == Decimal("1000.01") and price.control.error is None


def test_keys_the_field_takes():
    regex = make().control.input_filter.regex_string
    assert all(re.search(regex, text) for text in ("", "-1.234,5", "1 234"))
    assert not any(re.search(regex, text) for text in ("a", "1a", "R$ 1"))


def test_changing_the_format():
    price = make(value="1234.567", decimals=3)
    assert price.control.value == "1.234,567"
    price.decimals = 1
    assert price.control.value == "1.234,6" and str(price.value) == "1234.6"
    price.thousands = False
    assert price.control.value == "1234,6"
    price.control.value = "x"
    price.decimals = 0
    assert price.control.value == "x" and price.control.error == "1234"


def test_events(tmp_path, monkeypatch):
    monkeypatch.setattr("inspect.getfile", lambda cls: str(tmp_path / "x.py"))
    monkeypatch.setattr(typed_field, "request_update", lambda control: None)

    def child(kind, name, events, **props):
        return Node(id=str(uuid.uuid4()), type=kind, name=name, props=props, events=events)

    children = [
        child("NumberField", "price", {"on_change": "changed"}),
        child("Button", "ok", {"on_click": "clicked"}, default=True),
    ]
    root = Node(id=str(uuid.uuid4()), type="Form", name="main", children=children)
    save_form(FormDocument(schema_version=1, form=root), tmp_path / "main.pydeiform")
    calls = []

    class Main(Form):
        __pydeiform__ = "main.pydeiform"

        async def changed(self, event):
            calls.append(self.price.value)

        async def clicked(self, event):
            calls.append("ok")

    field = Main().price.control

    async def scenario():
        field.value = "1234,5"
        await field.on_submit(None)
        assert calls == [Decimal("1234.5"), "ok"] and field.value == "1.234,50"
        await field.on_blur(None)
        assert len(calls) == 2  # it did not change
        field.value = "12.50"
        await field.on_submit(None)
        assert calls[2:] == [None]  # no click with an invalid number

    asyncio.run(scenario())
