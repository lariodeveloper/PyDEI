"""The mask of a TextField (spec 2026-12-27-text-mask)."""

import asyncio
import re
import uuid

import pytest

from pydei.core import FormDocument, Node, save_form
from pydei.runtime import Form, typed_field
from pydei.runtime.components import COMPONENT_CLASSES
from pydei.runtime.renderer import build_control

CPF_CNPJ = "000.000.000-00|AA.AAA.AAA/AAAA-00"
PHONE = "(00) 0000-0000|(00) 00000-0000"


def make(**props):
    node = Node(id=str(uuid.uuid4()), type="TextField", name="doc", props=props)
    return COMPONENT_CLASSES["TextField"](node, *build_control(node, []))


def type_in(field, text, start=""):
    """Type at the end, one key at a time. Returns what is shown."""
    control = field.control
    field.value = start

    async def scenario():
        for key in text:
            control.value += key
            await control.on_change(None)

    asyncio.run(scenario())
    return control.value


@pytest.mark.parametrize(
    ("mask", "keys", "shown"),
    [
        ("00000-000", "01310", "01310"),
        ("00000-000", "01310100", "01310-100"),
        ("00000-000", "01310-100", "01310-100"),  # who types the punctuation too
        ("00000-000", "013101009", "01310-100"),  # one too many
        (PHONE, "1", "(1"),
        (PHONE, "1133334444", "(11) 3333-4444"),
        (PHONE, "11933334444", "(11) 93333-4444"),
        (CPF_CNPJ, "12345678901", "123.456.789-01"),
        (CPF_CNPJ, "12345678901234", "12.345.678/9012-34"),
        (CPF_CNPJ, "12abc", "12.ABC"),
        ("LLL-0A00", "ab1c1d23", "ABC-1D23"),
        ("00 %", "12", "12 %"),
    ],
)
def test_typing(mask, keys, shown):
    assert type_in(make(mask=mask), keys) == shown


def change(field, text):
    field.control.value = text
    asyncio.run(field.control.on_change(None))
    return field.control.value


def test_correcting():
    field = make(mask="000.000.000-00", value="12345678901")
    assert change(field, "123.456.789-0") == "123.456.789-0"  # deleted at the end
    assert change(field, "123.456.789-") == "123.456.789-"
    assert change(field, "123.456.789-5") == "123.456.789-5"
    # In the middle, the text waits: writing it again would move the cursor to the end.
    assert change(field, "13.456.789-5") == "13.456.789-5"
    assert change(field, "193.456.789-5") == "193.456.789-5"
    asyncio.run(field.control.on_blur(None))
    assert field.control.value == "193.456.789-5" and field.value == "1934567895"
    percent = make(mask="00 %", value="12")
    assert change(percent, "12 ") == "12 "  # the end of the mask can be deleted


def test_the_text_settles_when_the_user_leaves():
    field = make(mask="000.000.000-00")
    field.control.value = "12345.678-901"
    asyncio.run(field.control.on_blur(None))
    assert field.control.value == "123.456.789-01" and field.control.error is None
    field.control.value = "1234"
    asyncio.run(field.control.on_blur(None))
    assert field.control.value == "123.4" and field.control.error == "000.000.000-00"
    field.control.value = "-"
    asyncio.run(field.control.on_blur(None))
    assert field.control.value == "" and field.valid and field.control.error is None


def test_the_code_reads_it_without_the_punctuation():
    field = make(mask=CPF_CNPJ, value="123.456.789-01")
    assert (field.value, field.text, field.valid) == ("12345678901", "123.456.789-01", True)
    field.value = "12345678901234"
    assert field.text == "12.345.678/9012-34" and field.valid
    field.value = "123"
    assert (field.value, field.text, field.valid) == ("123", "123", False)
    assert field.control.error == "000.000.000-00"
    field.value = "12.abc"
    assert field.value == "12ABC" and field.control.error == "AA.AAA.AAA/AAAA-00"
    field.value = ""
    assert field.value == "" and field.valid and field.control.error is None
    assert {"text", "valid"} <= set(dir(field))


def test_a_text_that_does_not_fit_is_shown():
    field = make(mask="0000-0000", value="phone: 5")
    assert (field.text, field.valid, field.control.error) == ("phone: 5", False, "0000-0000")


def test_changing_the_mask():
    field = make(value="ab-12")
    assert field.value == field.text == "ab-12" and field.valid
    calls = []

    async def changed(e):
        calls.append(field.value)

    field.control.on_change = changed  # as the form does
    field.mask = "LL/00"
    assert (field.value, field.text) == ("AB12", "AB/12")
    field.value = ""
    type_in(field, "cd3")
    assert field.text == "CD/3" and calls == ["C", "CD", "CD3"]
    asyncio.run(field.control.on_blur(None))
    assert field.control.error
    field.mask = ""
    assert field.control.error is None and field.control.input_filter is None
    assert change(field, "any-thing") == field.value == "any-thing"


def test_without_a_mask_nothing_changes():
    field = make(value="a")
    assert field.control.on_change is None and field.control.input_filter is None
    field.control.error = "Taken"  # from the code of the app
    asyncio.run(field.control.on_blur(None))
    assert field.control.error == "Taken"


def test_keys_the_field_takes():
    regex = make(mask="00-00").control.input_filter.regex_string
    assert re.search(regex, "12-34") and re.search(regex, "") and not re.search(regex, "1a")
    assert make(mask="L0").control.input_filter is None


def test_events(tmp_path, monkeypatch):
    monkeypatch.setattr("inspect.getfile", lambda cls: str(tmp_path / "x.py"))
    monkeypatch.setattr(typed_field, "request_update", lambda control: None)

    def child(kind, name, events, **props):
        return Node(id=str(uuid.uuid4()), type=kind, name=name, props=props, events=events)

    children = [
        child("TextField", "one", {"on_change": "changed"}, mask="00-00"),
        child("TextField", "two", {"on_submit": "sent", "on_blur": "sent"}, mask="00-00"),
        child("Button", "ok", {"on_click": "clicked"}, default=True),
    ]
    root = Node(id=str(uuid.uuid4()), type="Form", name="main", children=children)
    save_form(FormDocument(schema_version=1, form=root), tmp_path / "main.pydeiform")
    calls = []

    class Main(Form):
        __pydeiform__ = "main.pydeiform"

        async def changed(self, event):
            calls.append(self.one.text)

        async def sent(self, event):
            calls.append(self.two.text)

        async def clicked(self, event):
            calls.append("ok")

    form = Main()

    async def scenario():
        one, two = form.one.control, form.two.control
        one.value = "123"
        await one.on_change(None)
        await one.on_submit(None)
        assert calls == ["12-3"]  # no click with an incomplete text
        one.value = "1234"
        await one.on_submit(None)
        assert calls[1:] == ["ok"]
        calls.clear()
        two.value = "1234"
        await two.on_submit(None)
        await two.on_blur(None)
        assert calls == ["12-34", "12-34"]  # its own method, and not the button

    asyncio.run(scenario())
