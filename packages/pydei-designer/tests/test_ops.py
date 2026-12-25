import pytest

from pydei.designer.ops import (
    OperationError,
    add_component,
    find_node,
    find_parent,
    move_component,
    prop_text,
    remove_component,
    rename_component,
    set_event,
    set_prop,
    set_side,
)


def names(container):
    return [c.name for c in container.children]


def test_add_component_into_container(make_doc):
    doc = make_doc(["button1"])
    col = doc.form.children[0]
    new = add_component(doc, "Label", col.id, 0)
    assert names(col) == ["label1", "button1"] and new.props == {}


def test_add_into_non_container_fails(make_doc):
    doc = make_doc(["button1"])
    with pytest.raises(OperationError):
        add_component(doc, "Label", doc.form.children[0].children[0].id, 0)


@pytest.mark.parametrize(
    "type_name,index", [("Slider", 0), ("Form", 0), ("Label", 5), ("Label", -1)]
)
def test_add_rejects_bad_type_or_index(make_doc, type_name, index):
    doc = make_doc([])
    with pytest.raises(OperationError):
        add_component(doc, type_name, doc.form.children[0].id, index)


@pytest.mark.parametrize(
    "src,slot,expected",
    [
        (0, 3, ["b", "c", "a"]),
        (0, 2, ["b", "a", "c"]),
        (2, 0, ["c", "a", "b"]),
        (1, 1, ["a", "b", "c"]),
    ],
)
def test_reorder_uses_slot_of_current_list(make_doc, src, slot, expected):
    doc = make_doc(["a", "b", "c"])
    col = doc.form.children[0]
    move_component(doc, col.children[src].id, col.id, slot)
    assert names(col) == expected


def test_move_between_containers(make_doc):
    doc = make_doc(["a"])
    col = doc.form.children[0]
    row = add_component(doc, "Row", col.id, 1)
    move_component(doc, col.children[0].id, row.id, 0)
    assert names(col) == ["row1"] and names(row) == ["a"]


def test_move_into_own_descendant_fails(make_doc):
    doc = make_doc([])
    col = doc.form.children[0]
    row = add_component(doc, "Row", col.id, 0)
    with pytest.raises(OperationError):
        move_component(doc, col.id, row.id, 0)
    with pytest.raises(OperationError):
        move_component(doc, row.id, row.id, 0)


def test_move_rejects_bad_target(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    with pytest.raises(OperationError):
        move_component(doc, col.children[0].id, col.children[1].id, 0)
    with pytest.raises(OperationError):
        move_component(doc, col.children[0].id, col.id, 9)
    assert names(col) == ["a", "b"]


def test_form_cannot_be_moved_or_removed(make_doc):
    doc = make_doc([])
    with pytest.raises(OperationError):
        remove_component(doc, doc.form.id)
    with pytest.raises(OperationError):
        move_component(doc, doc.form.id, doc.form.children[0].id, 0)


def test_remove_component(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    remove_component(doc, col.children[0].id)
    assert names(col) == ["b"]


def test_find_parent(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    assert find_parent(doc, col.children[1].id) == (col, 1)
    assert find_parent(doc, doc.form.id) is None


def test_set_prop_converts_inspector_text(make_doc):
    doc = make_doc(["a"])
    col = doc.form.children[0]
    set_prop(doc, col.id, "spacing", "24")
    assert col.props["spacing"] == 24


def test_set_prop_default_removes_key(make_doc):
    doc = make_doc(["a"])
    col = doc.form.children[0]
    set_prop(doc, col.id, "spacing", 24)
    set_prop(doc, col.id, "spacing", "10")
    assert "spacing" not in col.props
    set_prop(doc, col.id, "alignment", "center")
    assert col.props["alignment"] == "center"


@pytest.mark.parametrize(
    "name,text,value,shown",
    [
        ("width", " 120 ", 120, "120"),
        ("bgcolor", " primary ", "primary", "primary"),
        ("margin", "8", 8, "8"),
        ("margin", "left 8, top 4", {"left": 8, "top": 4}, "left 8, top 4"),
        ("margin", "Left: 8; bottom=2", {"left": 8, "bottom": 2}, "left 8, bottom 2"),
    ],
)
def test_set_prop_reads_the_new_types(make_doc, name, text, value, shown):
    doc = make_doc([])
    col = doc.form.children[0]
    set_prop(doc, col.id, name, text)
    assert col.props[name] == value
    assert prop_text(value) == shown


def test_empty_text_is_automatic(make_doc):
    doc = make_doc([])
    col = doc.form.children[0]
    for name, value in (("width", 10), ("bgcolor", "primary")):
        set_prop(doc, col.id, name, value)
        set_prop(doc, col.id, name, " ")
        assert name not in col.props
    assert prop_text(None) == ""


@pytest.mark.parametrize(
    "value,side,text,expected",
    [
        (0, "left", "8", {"left": 8}),
        (None, "top", " 4 ", {"top": 4}),
        (8, "top", "4", {"left": 8, "top": 4, "right": 8, "bottom": 8}),
        ({"left": 8, "top": 8, "right": 8}, "bottom", "8", 8),
        ({"left": 8}, "left", "", 0),
    ],
)
def test_set_side(value, side, text, expected):
    assert set_side(value, side, text) == expected


@pytest.mark.parametrize("text", ["x", "-1", "1.5"])
def test_set_side_rejects_invalid(text):
    with pytest.raises(OperationError, match="left: "):
        set_side(0, "left", text)


def test_set_prop_converts_float_text(make_doc, monkeypatch):
    from dataclasses import replace

    from pydei.core import REGISTRY, PropSpec

    spec = REGISTRY["Column"]
    monkeypatch.setitem(
        REGISTRY, "Column", replace(spec, props=(*spec.props, PropSpec("ratio", float, 1.0)))
    )
    doc = make_doc([])
    col = doc.form.children[0]
    set_prop(doc, col.id, "ratio", "1.5")
    assert col.props["ratio"] == 1.5
    with pytest.raises(OperationError):
        set_prop(doc, col.id, "ratio", "x")


@pytest.mark.parametrize(
    "name,value",
    [
        ("spacing", "abc"),
        ("spacing", True),
        ("alignment", "middle"),
        ("nope", 1),
        ("spacing", ""),
        ("width", "-1"),
        ("bgcolor", "red"),
        ("margin", ""),
        ("margin", "middle 8"),
        ("margin", "8 8"),
    ],
)
def test_set_prop_rejects_invalid(make_doc, name, value):
    doc = make_doc([])
    with pytest.raises(OperationError):
        set_prop(doc, doc.form.children[0].id, name, value)


def test_set_prop_on_unknown_type_fails(make_doc):
    doc = make_doc(["a"])
    doc.form.children[0].children[0].type = "Slider"
    with pytest.raises(OperationError):
        set_prop(doc, doc.form.children[0].children[0].id, "value", 1)


def test_rename_validates(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    rename_component(doc, col.children[0].id, "title")
    assert col.children[0].name == "title"
    rename_component(doc, col.children[0].id, "title")
    for bad in ["b", "class", "page"]:
        with pytest.raises(OperationError):
            rename_component(doc, col.children[0].id, bad)


def test_form_cannot_be_renamed(make_doc):
    doc = make_doc([])
    with pytest.raises(OperationError):
        rename_component(doc, doc.form.id, "other")


def test_set_event(make_doc):
    doc = make_doc([])
    col = doc.form.children[0]
    btn = add_component(doc, "Button", col.id, 0)
    set_event(doc, btn.id, "on_click", "on_button1_click")
    assert btn.events == {"on_click": "on_button1_click"}
    set_event(doc, btn.id, "on_click", "")
    assert btn.events == {}
    set_event(doc, btn.id, "on_click", "")
    with pytest.raises(OperationError):
        set_event(doc, btn.id, "on_hover", "x")
    with pytest.raises(OperationError):
        set_event(doc, btn.id, "on_click", "not valid")


def test_set_event_on_unknown_type_fails(make_doc):
    doc = make_doc(["a"])
    doc.form.children[0].children[0].type = "Slider"
    with pytest.raises(OperationError):
        set_event(doc, doc.form.children[0].children[0].id, "on_click", "x")


def test_unknown_id(make_doc):
    doc = make_doc([])
    assert find_node(doc, "missing") is None
    with pytest.raises(OperationError):
        remove_component(doc, "missing")
