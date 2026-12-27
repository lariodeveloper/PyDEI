import json
import uuid
from pathlib import Path

import pytest

from pydei.core import FormDocument, Node
from pydei.core.serialization import FormError, dumps, loads

DATA = Path(__file__).parent / "data"
CANONICAL = (DATA / "canonical.pydeiform").read_text(encoding="utf-8")


def test_round_trip_is_byte_identical():
    assert dumps(loads(CANONICAL)) == CANONICAL


def test_output_format():
    out = dumps(loads(CANONICAL))
    assert out.endswith("}\n") and "\r" not in out
    assert out.index('"id"') < out.index('"type"') < out.index('"name"') < out.index('"props"')


def test_default_props_are_omitted():
    doc = loads(CANONICAL)
    doc.form.children[0].props["spacing"] = 10  # Column default
    assert '"spacing"' not in dumps(doc)


def test_spacing_sides_have_a_fixed_order():
    doc = loads(CANONICAL)
    doc.form.children[0].props["margin"] = {"bottom": 1, "left": 2}
    out = dumps(doc)
    assert out.index('"left": 2') < out.index('"bottom": 1')
    assert dumps(loads(out)) == out


def test_automatic_is_omitted():
    doc = loads(CANONICAL)
    doc.form.children[0].props["width"] = None
    assert dumps(doc) == CANONICAL


def test_unknown_fields_are_preserved_after_known_ones():
    text = CANONICAL.replace('"schema_version": 1,', '"schema_version": 1,\n  "zeta": {"a": 1},')
    out = dumps(loads(text))
    assert '"zeta"' in out and out.index('"metadata"') < out.index('"zeta"')


def test_unknown_node_fields_are_preserved_after_known_ones():
    text = CANONICAL.replace('"name": "label1",', '"name": "label1",\n"x_extra": 1,')
    out = dumps(loads(text))
    assert out.index('"children": []') < out.index('"x_extra": 1')


def test_unknown_component_type_keeps_all_props():
    doc = loads(CANONICAL)
    doc.form.children[0].children[0].type = "Slider"
    doc.form.children[0].children[0].props = {"value": "Label"}
    assert '"value": "Label"' in dumps(doc)


def test_non_ascii_is_not_escaped():
    doc = loads(CANONICAL)
    doc.form.props["title"] = "Cadastro Ação"
    assert "Cadastro Ação" in dumps(doc)


def test_loads_accepts_bom_and_crlf():  # Review focus 1
    text = "﻿" + CANONICAL.replace("\n", "\r\n")
    assert dumps(loads(text)) == CANONICAL


def test_iter_nodes_depth_first():
    names = [n.name for n in loads(CANONICAL).iter_nodes()]
    assert names == ["main_window", "column1", "label1", "button1"]


@pytest.mark.parametrize("text", ["not json", "[]", '{"schema_version": 1}'])
def test_invalid_input_raises_form_error(text):
    with pytest.raises(FormError):
        loads(text)


def test_empty_options_are_omitted():
    select = Node(id=str(uuid.uuid4()), type="Select", name="s", props={"options": []})
    doc = FormDocument(schema_version=1, form=select)
    assert '"options"' not in dumps(doc)
    select.props["options"] = ["SP"]
    assert loads(dumps(doc)).form.props == {"options": ["SP"]}


def test_column_fields_have_a_fixed_order():
    columns = [{"decimals": 0, "format": "number", "align": "end", "width": 80, "title": "Age"}]
    table = Node(id=str(uuid.uuid4()), type="Table", name="t", props={"columns": columns})
    out = dumps(FormDocument(schema_version=1, form=table))
    places = [out.index(f'"{name}"') for name in ("title", "width", "align", "format", "decimals")]
    assert places == sorted(places)
    assert dumps(loads(out)) == out


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: [], "the document: expected an object, got list"),
        (lambda d: d | {"schema_version": "1"}, "schema_version: expected an integer, got str"),
        (lambda d: d | {"schema_version": True}, "schema_version: expected an integer, got bool"),
        (lambda d: d | {"metadata": []}, "metadata: expected an object, got list"),
        (lambda d: {"schema_version": 1}, "form: missing"),
        (lambda d: d | {"form": 5}, "form: expected an object, got int"),
        (lambda d: d | {"form": {"type": "Form", "name": "f"}}, "form.id: missing"),
        (lambda d: d | {"form": d["form"] | {"name": 5}}, "form.name: expected a text, got int"),
        (lambda d: d | {"form": d["form"] | {"children": {}}}, "form.children: expected a list"),
        (
            lambda d: d | {"form": d["form"] | {"children": [None]}},
            "form.children[0]: expected an object, got NoneType",
        ),
        (
            lambda d: d | {"form": d["form"] | {"events": {"on_load": 1}}},
            "form.events.on_load: expected a text, got int",
        ),
    ],
)
def test_wrong_structure_says_where(change, message):
    with pytest.raises(FormError, match="Invalid form structure") as error:
        loads(json.dumps(change(json.loads(CANONICAL))))
    assert message in str(error.value)


def nested(levels):
    node = '{"id": "a", "type": "Column", "name": "c", "children": ['
    return '{"schema_version": 1, "form": ' + node * levels + "]}" * levels + "}"


@pytest.mark.parametrize("levels", [101, 100_000])
def test_too_many_levels_are_an_error(levels):
    with pytest.raises(FormError, match="too many levels"):
        loads(nested(levels))
    assert loads(dumps(loads(nested(100))))


def test_what_is_left_out_has_a_value_of_its_own():
    text = '{"schema_version": 1, "form": {"id": "a", "type": "Form", "name": "f"}}'
    one, two = loads(text), loads(text)
    one.form.props["title"] = "T"
    one.metadata["a"] = 1
    assert (two.form.props, two.form.events, two.form.children, two.metadata) == ({}, {}, [], {})
    assert (one.form.extra, one.extra) == ({}, {})
