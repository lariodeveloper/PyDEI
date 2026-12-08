import uuid
from pathlib import Path

import pytest

from pydei.core import (
    FormDocument,
    FormError,
    Node,
    check_value,
    get_spec,
    is_valid_name,
    load_form,
    save_form,
    validate,
)


def node(type_, name, **kw):
    return Node(id=str(uuid.uuid4()), type=type_, name=name, **kw)


def doc_with(*children):
    root = node(
        "Form", "main_window", children=[node("Column", "column1", children=list(children))]
    )
    return FormDocument(schema_version=1, form=root)


def errors(doc):
    return [(i.path, i.message) for i in validate(doc) if i.severity == "error"]


def test_valid_document_has_no_issues():
    assert (
        validate(doc_with(node("Button", "button1", events={"on_click": "on_button1_click"}))) == []
    )


@pytest.mark.parametrize(
    "name",
    [
        "class",
        "match",
        "_x",
        "on_click",
        "page",
        "controls",
        "components",
        "handler",
        "load_event",
        "1a",
        "a-b",
        "",
    ],
)
def test_invalid_names(name):  # Review focus 3
    assert not is_valid_name(name)


def test_valid_name():
    assert is_valid_name("button1") and is_valid_name("Title_Label")


def test_duplicate_name_and_id():
    a = node("Label", "label1")
    b = node("Label", "label1")
    b.id = a.id
    paths = [p for p, _ in errors(doc_with(a, b))]
    assert "form.children[0].children[1].name" in paths
    assert "form.children[0].children[1].id" in paths


def test_id_must_be_uuid():
    paths = [p for p, _ in errors(doc_with(Node(id="x", type="Label", name="label1")))]
    assert paths == ["form.children[0].children[0].id"]


def test_children_in_non_container():
    bad = node("Button", "button1", children=[node("Label", "label1")])
    assert errors(doc_with(bad))[0][0] == "form.children[0].children[0].children"


@pytest.mark.parametrize("props", [{"size": True}, {"size": "14"}, {"value": 3}, {"bold": 1}])
def test_wrong_prop_type(props):
    assert errors(doc_with(node("Label", "label1", props=props)))


def test_check_value():
    size = get_spec("Label").prop("size")
    assert check_value(size, 3) is None
    assert check_value(size, True) and check_value(size, 1.5)
    assert check_value(get_spec("Column").prop("alignment"), "center") is None


def test_float_accepts_int():
    from pydei.core import PropSpec

    ratio = PropSpec("ratio", float, 1.0)
    assert check_value(ratio, 2) is None and check_value(ratio, 2.5) is None
    assert check_value(ratio, False)


def test_choice_out_of_range():
    d = doc_with()
    d.form.children[0].props["alignment"] = "middle"
    assert errors(d) == [("form.children[0].props.alignment", errors(d)[0][1])]


def test_newer_schema_version():
    d = doc_with()
    d.schema_version = 2
    assert "newer version" in errors(d)[0][1]


def test_older_schema_version():
    d = doc_with()
    d.schema_version = 0
    assert errors(d)[0][0] == "schema_version"


def test_root_must_be_form():
    d = doc_with()
    d.form.type = "Column"
    assert errors(d)


def test_invalid_handler_name():
    assert errors(doc_with(node("Button", "button1", events={"on_click": "not valid"})))


def test_unknown_type_prop_event_are_warnings():
    d = doc_with(
        node("Slider", "slider1", props={"x": 1}),
        node("Button", "button1", props={"color": "red"}, events={"on_hover": "h"}),
    )
    assert errors(d) == []
    assert len([i for i in validate(d) if i.severity == "warning"]) == 3


def test_form_name_may_match_file_name():
    d = doc_with()
    d.form.name = "page"
    assert errors(d)
    assert validate(d, form_name="page") == []


def test_load_form_fixes_name_from_file(tmp_path: Path):
    path = tmp_path / "customer_form.pydeiform"
    save_form(doc_with(), path)
    doc, warnings = load_form(path)
    assert doc.form.name == "customer_form"
    assert any("customer_form" in w.message for w in warnings)


def test_load_form_raises_with_issues(tmp_path: Path):
    path = tmp_path / "main_window.pydeiform"
    save_form(doc_with(node("Label", "class")), path)
    with pytest.raises(FormError) as exc:
        load_form(path)
    assert exc.value.issues[0].path.endswith(".name")
    assert ".name" in str(exc.value)


def test_load_form_rejects_non_utf8(tmp_path: Path):
    path = tmp_path / "main_window.pydeiform"
    path.write_bytes(b"\xff\xfe{}")
    with pytest.raises(FormError):
        load_form(path)


def test_save_form_writes_lf_utf8(tmp_path: Path):
    path = tmp_path / "main_window.pydeiform"
    save_form(doc_with(), path)
    raw = path.read_bytes()
    assert b"\r\n" not in raw and not raw.startswith(b"\xef\xbb\xbf")


def test_load_form_replaces_invalid_name_from_file(tmp_path: Path):
    path = tmp_path / "main_window.pydeiform"
    d = doc_with()
    d.form.name = "class"
    save_form(d, path)
    assert load_form(path)[0].form.name == "main_window"


def test_valid_props_have_no_issues():
    assert validate(doc_with(node("Label", "label1", props={"value": "Hi", "size": 20}))) == []
