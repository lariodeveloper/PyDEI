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
    columns = [{"align": "end", "width": 80, "title": "Age"}]
    table = Node(id=str(uuid.uuid4()), type="Table", name="t", props={"columns": columns})
    out = dumps(FormDocument(schema_version=1, form=table))
    assert out.index('"title"') < out.index('"width"') < out.index('"align"')
    assert dumps(loads(out)) == out
