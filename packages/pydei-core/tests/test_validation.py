import uuid
from pathlib import Path

import pytest

from pydei.core import (
    Columns,
    Date,
    FormDocument,
    FormError,
    FormName,
    IconName,
    Mask,
    MenuName,
    Node,
    Number,
    Options,
    PropSpec,
    Shortcut,
    check_value,
    get_spec,
    is_valid_name,
    load_form,
    not_an_option,
    save_form,
    shortcut_text,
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
        "parent_form",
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


def test_automatic():
    assert check_value(get_spec("Label").prop("width"), None) is None
    assert check_value(get_spec("Label").prop("size"), None)


@pytest.mark.parametrize("value", ["#253142", "#AbCdEf", "primary", "on_surface", None])
def test_color(value):
    assert check_value(get_spec("Label").prop("bgcolor"), value) is None


@pytest.mark.parametrize("value", ["red", "#fff", "#25314g", "#253142\n", ""])
def test_unknown_color(value):
    assert "is not a color" in check_value(get_spec("Label").prop("bgcolor"), value)


def test_color_of_the_wrong_type():
    assert check_value(get_spec("Label").prop("bgcolor"), 3) == "expected a color, got int"


@pytest.mark.parametrize("value", [0, 8, {}, {"left": 8, "top": 0}])
def test_spacing(value):
    assert check_value(get_spec("Label").prop("margin"), value) is None


@pytest.mark.parametrize("value", [-1, True, None, "8", {"middle": 1}, {"left": -1}, {"left": "1"}])
def test_invalid_spacing(value):
    assert check_value(get_spec("Label").prop("margin"), value)


def test_spacing_sides():
    from pydei.core import spacing_sides

    assert spacing_sides(8) == (8, 8, 8, 8)
    assert spacing_sides({"bottom": 4, "left": 1}) == (1, 0, 0, 4)


def test_minimum():
    assert check_value(get_spec("Label").prop("width"), -1) == "must be 0 or more"
    assert check_value(get_spec("TextField").prop("max_length"), 0) == "must be 1 or more"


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
        node("Button", "button1", props={"shade": "red"}, events={"on_hover": "h"}),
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


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ([], None),
        (["SP", "RJ"], None),
        (("SP",), None),
        ("SP", "expected a list of texts, got str"),
        (["SP", 1], "each option must be a text"),
        (["SP", " "], "each option must be a text"),
        (["a\nb"], "each option must be a text"),
        (["SP", "RJ", "SP"], "'SP' is repeated"),
    ],
)
def test_options(value, message):
    assert check_value(PropSpec("options", Options, ()), value) == message


@pytest.mark.parametrize("kind", ["Select", "RadioGroup"])
def test_the_value_must_be_an_option(kind):
    select = node(kind, "s", props={"options": ["SP"], "value": "RJ"})
    [issue] = validate(doc_with(select))
    assert (issue.severity, issue.path) == ("warning", "form.children[0].children[0].props.value")
    assert issue.message == "'RJ' is not one of the options: SP"
    select.props["value"] = "SP"
    assert validate(doc_with(select)) == []
    select.props = {"options": 3, "value": "SP"}  # only the wrong type is reported
    assert [i.severity for i in validate(doc_with(select))] == ["error"]


def test_properties_that_depend_on_the_container():
    label = node("Label", "label1", props={"left": 8})
    assert validate(doc_with(node("Stack", "stack1", children=[label]))) == []
    [issue] = validate(doc_with(label))
    assert (issue.severity, issue.message) == ("warning", "Unknown property 'left' for Label")
    label.props = {"column_span": 0}
    grid = doc_with(node("Grid", "grid1", children=[label]))
    path = "form.children[0].children[0].children[0].props.column_span"
    assert errors(grid) == [(path, "must be 1 or more")]


def test_tabs_only_in_a_tab_view():
    tabs = node("TabView", "tabs", children=[node("Tab", "tab1")])
    assert validate(doc_with(tabs)) == []
    tabs.children.append(node("Label", "label1"))
    path = "form.children[0].children[0].children[1]"
    assert errors(doc_with(tabs)) == [(path, "Label cannot be in a TabView")]
    assert errors(doc_with(node("Tab", "tab2")))[0][1] == "Tab cannot be in a Column"


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", None),
        ("customers", None),
        (3, "expected the name of a form, got int"),
        ("forms/customers", "'forms/customers' is not the name of a form"),
        ("class", "'class' is not the name of a form"),
    ],
)
def test_form_names(value, message):
    assert check_value(PropSpec("form", FormName, ""), value) == message


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ([], None),
        ([{"title": "Name"}, {"title": "", "width": 80, "align": "end"}], None),
        (({"title": "Name", "width": None},), None),
        ("Name", "expected a list of columns, got str"),
        (["Name"], "each column must be like {'title': 'Name'}"),
        ([{"width": 80}], "each column must be like {'title': 'Name'}"),
        (
            [{"title": "Name", "size": 8}],
            "'size' is not one of: title, width, align, format, decimals",
        ),
        ([{"title": "a\nb"}], "a title must be a text in one line"),
        ([{"title": 3}], "a title must be a text in one line"),
        ([{"title": "Name", "width": 0}], "a width must be a whole number, 1 or more"),
        ([{"title": "Name", "width": True}], "a width must be a whole number, 1 or more"),
        ([{"title": "Name", "align": "left"}], "'left' is not one of: start, center, end"),
        (
            [{"title": "Paid", "format": "number", "decimals": 0}, {"title": "", "format": None}],
            None,
        ),
        ([{"title": "Due", "format": "money"}], "'money' is not one of: text, number, date"),
        ([{"title": "Due", "decimals": -1}], "decimals must be a whole number, from 0 to 20"),
        ([{"title": "Due", "decimals": 21}], "decimals must be a whole number, from 0 to 20"),
        ([{"title": "Due", "decimals": "2"}], "decimals must be a whole number, from 0 to 20"),
    ],
)
def test_columns(value, message):
    assert check_value(PropSpec("columns", Columns, ()), value) == message


def test_a_dialog_is_a_root_with_its_own_reserved_names():
    dialog = node("Dialog", "ask", children=[node("Button", "close")])
    doc = FormDocument(schema_version=1, form=dialog)
    assert errors(doc) == [("form.children[0].name", "Invalid name 'close'")]
    dialog.children[0].name = "ok"
    assert validate(doc) == []
    assert validate(doc_with(node("Button", "close"))) == []  # only in a Dialog
    assert is_valid_name("show") and not is_valid_name("show", "Dialog")
    path = "form.children[0].children[0]"
    assert errors(doc_with(node("Dialog", "ask"))) == [(path, "Dialog cannot be in a Column")]
    doc.form = node("Column", "column1")
    assert ("form.type", "Root component must be a Form or Dialog, not Column") in errors(doc)


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("2026-12-31", None),
        (None, None),
        (20261231, "expected a date, got int"),
        *(
            (text, f"{text!r} is not a date: use YYYY-MM-DD, such as 2026-12-31")
            for text in ("2026-02-30", "20261231", "31/12/2026", "", "2026-W01-1")
        ),
    ],
)
def test_dates(value, message):
    assert check_value(PropSpec("value", Date, None), value) == message


def test_a_date_is_between_its_limits():
    props = {"value": "2026-06-15", "min_date": "2026-01-01", "max_date": "2026-12-31"}
    picker = node("DatePicker", "due", props=props)
    assert validate(doc_with(picker)) == []
    props["value"] = "2025-12-31"
    [issue] = validate(doc_with(picker))
    assert issue.severity == "warning"
    assert issue.message == "2025-12-31 is before the min_date, 2026-01-01"
    props["value"] = "2027-01-01"
    assert validate(doc_with(picker))[0].message == "2027-01-01 is after the max_date, 2026-12-31"
    del props["min_date"], props["max_date"]
    assert validate(doc_with(picker)) == []


@pytest.mark.parametrize("value", ["0", "-1.5", "1234.50", "0.001", None])
def test_numbers(value):
    assert check_value(PropSpec("value", Number, None), value) is None


WRONG_NUMBERS = ["", "1,5", "1.234,56", "1.", ".5", "1e3", "NaN", "\u0663", "1\n"]


@pytest.mark.parametrize("value", WRONG_NUMBERS)
def test_what_is_not_a_number(value):
    message = check_value(PropSpec("value", Number, None), value)
    assert message == f"{value!r} is not a number: use a dot, such as 1234.50"


def test_a_number_is_a_text():
    message = check_value(PropSpec("value", Number, None), 1.5)
    assert message == "expected a number in a text, got float"


def test_a_number_is_between_its_limits():
    props = {"value": "9", "min_value": "-1", "max_value": "10"}
    field = node("NumberField", "price", props=props)
    assert validate(doc_with(field)) == []
    props["value"] = "10.01"
    [issue] = validate(doc_with(field))
    assert (issue.severity, issue.message) == ("warning", "10.01 is more than the max_value, 10")
    props["value"] = "-2"
    assert validate(doc_with(field))[0].message == "-2 is less than the min_value, -1"


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", None),
        ("000.000.000-00|AA.AAA.AAA/AAAA-00", None),
        ("LLL-0A00", None),
        (5, "expected a mask, got int"),
        ("+55 (00)", "'5' cannot be in a mask: use 0, L, A, | and punctuation"),
        ("0\n0", "'\\n' cannot be in a mask: use 0, L, A, | and punctuation"),
        ("00|", "a mask must have at least one 0, L or A"),
        ("--", "a mask must have at least one 0, L or A"),
    ],
)
def test_masks(value, message):
    assert check_value(PropSpec("mask", Mask, ""), value) == message


@pytest.mark.parametrize(
    "value",
    [
        *("", "F2", "F12", "Shift+F2", "Ctrl+N", "Ctrl+1", "Alt+N", "Ctrl+Shift+S", "Alt+Shift+F2"),
        *("Insert", "Delete"),
    ],
)
def test_shortcuts(value):
    assert check_value(PropSpec("shortcut", Shortcut, ""), value) is None


@pytest.mark.parametrize(
    "value",
    [
        *("N", "Shift+N", "ctrl+n", "Ctrl+Alt+N", "Shift+Ctrl+N", "F13", "F0", "Ctrl+", "Escape"),
        *("Shift+Delete", "Ctrl+Insert"),
    ],
)
def test_what_is_not_a_shortcut(value):
    message = check_value(PropSpec("shortcut", Shortcut, ""), value)
    assert message.startswith(f"{value!r} is not a shortcut")


def test_shortcuts_of_windows():
    prop = PropSpec("shortcut", Shortcut, "")
    for value in ("Ctrl+C", "Ctrl+Z", "Alt+F4"):
        assert check_value(prop, value) == f"Windows already uses {value}"
    assert check_value(prop, 2) == "expected a shortcut, got int"


def test_the_text_of_a_shortcut():
    assert shortcut_text("n", ctrl=True, shift=True) == "Ctrl+Shift+N"
    assert shortcut_text("F2", alt=True) == "Alt+F2"
    assert shortcut_text("DELETE") == "Delete"
    assert shortcut_text("") == ""


def test_names_of_icons_and_menus():
    icon, menu = PropSpec("icon", IconName, ""), PropSpec("context_menu", MenuName, "")
    assert check_value(icon, "") is check_value(icon, "add_circle") is None
    assert "is not the name of an icon" in check_value(icon, "Add Circle")
    assert check_value(icon, 1) == "expected the name of an icon, got int"
    assert check_value(menu, "") is check_value(menu, "row_menu") is None
    assert check_value(menu, "row menu") == "'row menu' is not the name of a menu"
    assert check_value(menu, 1) == "expected the name of a menu, got int"


def test_a_menu_that_is_not_there():
    doc = doc_with(node("Table", "table1", props={"context_menu": "row_menu"}))
    [issue] = validate(doc)
    assert issue.severity == "warning"
    assert issue.message == "There is no ContextMenu 'row_menu'"
    doc.form.children.append(node("ContextMenu", "row_menu"))
    assert validate(doc) == []


def test_the_error_shows_the_options():
    assert not_an_option("a", []) == "'a' is not one of the options: there are none"
    assert not_an_option("a", ["b", 1]) == "'a' is not one of the options: b, 1"
    assert not_an_option("a", range(12)).endswith(": 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, ...")
