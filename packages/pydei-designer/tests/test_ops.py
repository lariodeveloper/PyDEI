from copy import deepcopy

import pytest

from pydei.designer import ops
from pydei.designer.ops import (
    OperationError,
    add_component,
    find_node,
    find_parent,
    move_components,
    open_tab,
    parse_options,
    paste_components,
    place_components,
    prop_text,
    remove_components,
    rename_component,
    rename_method,
    resize,
    set_event,
    set_prop,
    set_props,
    set_side,
    slot_towards,
    top_nodes,
    wrap_components,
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
    move_components(doc, [col.children[src].id], col.id, slot)
    assert names(col) == expected


def test_move_between_containers(make_doc):
    doc = make_doc(["a"])
    col = doc.form.children[0]
    row = add_component(doc, "Row", col.id, 1)
    move_components(doc, [col.children[0].id], row.id, 0)
    assert names(col) == ["row1"] and names(row) == ["a"]


def test_move_into_own_descendant_fails(make_doc):
    doc = make_doc([])
    col = doc.form.children[0]
    row = add_component(doc, "Row", col.id, 0)
    with pytest.raises(OperationError):
        move_components(doc, [col.id], row.id, 0)
    with pytest.raises(OperationError):
        move_components(doc, [row.id], row.id, 0)


def test_move_rejects_bad_target(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    with pytest.raises(OperationError):
        move_components(doc, [col.children[0].id], col.children[1].id, 0)
    with pytest.raises(OperationError):
        move_components(doc, [col.children[0].id], col.id, 9)
    assert names(col) == ["a", "b"]


def test_form_cannot_be_moved_or_removed(make_doc):
    doc = make_doc([])
    with pytest.raises(OperationError):
        remove_components(doc, [doc.form.id])
    with pytest.raises(OperationError):
        move_components(doc, [doc.form.id], doc.form.children[0].id, 0)


def test_remove_component(make_doc):
    doc = make_doc(["a", "b"])
    col = doc.form.children[0]
    remove_components(doc, [col.children[0].id])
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


def test_rename_a_method_in_every_event(make_doc):
    doc = make_doc(["a", "b"])
    a, b = doc.form.children[0].children
    a.events, b.events = {"on_click": "save"}, {"on_click": "save", "on_change": "other"}
    rename_component(doc, a.id, "c", {"save": "keep"})
    assert (a.name, a.events) == ("c", {"on_click": "keep"})
    assert b.events == {"on_click": "keep", "on_change": "other"}
    with pytest.raises(OperationError):
        rename_method(doc, "keep", "not valid")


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
        remove_components(doc, ["missing"])


# Several components (spec 2026-12-25-copy-paste)


def ids(doc, *wanted):
    by_name = {n.name: n.id for n in doc.iter_nodes()}
    return [by_name[name] for name in wanted]


@pytest.fixture
def nested(make_doc):
    """column1 > button1, row1 > (button2, button3), button4"""
    doc = make_doc(["button1", "button2", "button3", "button4"])
    column = doc.form.children[0]
    row = add_component(doc, "Row", column.id, 1)
    move_components(doc, ids(doc, "button2", "button3"), row.id, 0)
    assert names(column) == ["button1", "row1", "button4"]
    return doc


def test_top_nodes(nested):
    wanted = ids(nested, "button4", "button3", "row1", "main_window")
    assert [n.name for n in top_nodes(nested, wanted)] == ["row1", "button4"]


def test_remove_several(nested):
    remove_components(nested, ids(nested, "row1", "button3", "button4"))
    assert names(nested.form.children[0]) == ["button1"]


def test_remove_nothing_fails(nested):
    assert find_parent(nested, nested.form.id) is None
    with pytest.raises(OperationError):
        remove_components(nested, [])
    with pytest.raises(OperationError):
        remove_components(nested, ["missing"])


@pytest.mark.parametrize(
    ("index", "order"),
    [
        (0, ["c", "e", "a", "b", "d"]),
        (3, ["a", "b", "c", "e", "d"]),  # between the two
        (5, ["a", "b", "d", "c", "e"]),
    ],
)
def test_move_several_keeps_the_order_of_the_tree(make_doc, index, order):
    doc = make_doc(["a", "b", "c", "d", "e"])
    column = doc.form.children[0]
    move_components(doc, ids(doc, "e", "c"), column.id, index)
    assert names(column) == order


def test_move_several_from_two_containers(nested):
    column = nested.form.children[0]
    move_components(nested, ids(nested, "button4", "button2"), column.id, 0)
    assert names(column) == ["button2", "button4", "button1", "row1"]


def test_move_several_into_one_of_them_fails(nested):
    before = deepcopy(nested)
    with pytest.raises(OperationError):
        move_components(nested, ids(nested, "button1", "row1"), ids(nested, "row1")[0], 0)
    assert nested == before


def test_paste_renames_what_is_taken(nested):
    column = nested.form.children[0]
    row = column.children[1]
    row.children[0].events["on_click"] = "on_ok"
    row.children[0].props["text"] = "OK"
    (copy,) = paste_components(nested, [row], column.id, 3, keep_events=True)
    assert column.children[3] is copy
    assert copy.name == "row2" and names(copy) == ["button5", "button6"]
    assert copy.children[0].props == {"text": "OK"}
    assert copy.children[0].events == {"on_click": "on_ok"}
    copy.children[0].props["text"] = "Other"
    assert row.children[0].props == {"text": "OK"}
    every = [n.id for n in nested.iter_nodes()]
    assert len(set(every)) == len(every)


def test_paste_in_another_form(nested, make_doc):
    row = nested.form.children[0].children[1]
    row.name = "actions"
    row.children[0].events["on_click"] = "on_ok"
    other = make_doc(["button3"])
    (copy,) = paste_components(other, [row], other.form.id, 0, keep_events=False)
    assert copy.name == "actions" and names(copy) == ["button2", "button1"]
    assert copy.children[0].events == {}
    assert row.children[0].events == {"on_click": "on_ok"}


def test_paste_does_not_take_the_name_of_the_next_one(make_doc):
    doc = make_doc(["button1"])
    source = make_doc(["button1", "button2"]).form.children[0].children
    copies = paste_components(doc, source, doc.form.children[0].id, 1, keep_events=True)
    assert [c.name for c in copies] == ["button3", "button2"]


def test_paste_into_a_button_fails(make_doc):
    doc = make_doc(["button1"])
    button = doc.form.children[0].children[0]
    with pytest.raises(OperationError):
        paste_components(doc, [button], button.id, 0, keep_events=True)


def test_wrap(nested):
    column = nested.form.children[0]
    new = wrap_components(nested, ids(nested, "button4", "button1"), "Row")
    assert names(column) == ["row2", "row1"] and column.children[0] is new
    assert names(new) == ["button1", "button4"]
    wrap_components(nested, [column.id], "Column")
    assert names(nested.form) == ["column2"]


@pytest.mark.parametrize(
    ("wanted", "kind"),
    [
        (["button1", "button2"], "Row"),  # in two containers
        (["button1"], "Button"),
        (["main_window"], "Row"),
        ([], "Row"),
    ],
)
def test_wrap_rejects(nested, wanted, kind):
    before = deepcopy(nested)
    with pytest.raises(OperationError):
        wrap_components(nested, ids(nested, *wanted), kind)
    assert nested == before


def test_set_props_is_all_or_nothing(make_doc):
    doc = make_doc(["button1"])
    button = doc.form.children[0].children[0]
    label = add_component(doc, "Label", doc.form.children[0].id, 0)
    set_props(doc, "size", {button.id: "20", label.id: 30})
    assert button.props == {"size": 20} and label.props == {"size": 30}
    with pytest.raises(OperationError):
        set_props(doc, "size", {button.id: 40, label.id: "big"})
    assert button.props == {"size": 20}


def test_a_missing_component_fails(nested):
    with pytest.raises(OperationError):
        set_props(nested, "text", {"missing": "OK"})
    with pytest.raises(OperationError):
        move_components(nested, ids(nested, "button1"), "missing", 0)


# Keyboard (spec 2026-12-26-keyboard-designer)


@pytest.mark.parametrize(
    ("wanted", "direction", "place"),
    [
        (["row1"], "up", ("column1", 0)),
        (["row1"], "down", ("column1", 3)),
        (["button1"], "up", None),
        (["button4"], "down", None),
        (["button1", "row1"], "down", ("column1", 3)),
        (["button2"], "left", ("column1", 2)),
        (["column1"], "left", None),  # the form is the last container
        (["button4"], "right", ("row1", 2)),  # the one above
        (["button1"], "right", ("row1", 2)),  # the one below
        (["button3"], "right", None),
        (["button1", "button2"], "up", None),  # in two containers
        (["main_window"], "up", None),
    ],
)
def test_slot_towards(nested, wanted, direction, place):
    by_id = {n.id: n.name for n in nested.iter_nodes()}
    found = slot_towards(nested, ids(nested, *wanted), direction)
    assert (found and (by_id[found[0]], found[1])) == place
    if found:
        move_components(nested, ids(nested, *wanted), *found)


def test_parse_options():
    assert parse_options(" SP \n\n  RJ\n") == ["SP", "RJ"]
    assert parse_options(" \n") == []
    assert parse_options("SP, RJ,\n") == ["SP", "RJ"]
    assert parse_options("Silva, Ana\nSouza, Rui") == ["Silva, Ana", "Souza, Rui"]
    assert parse_options("Paid, net", commas=False) == ["Paid, net"]


def test_options_of_a_select(make_doc):
    doc = make_doc([])
    select = add_component(doc, "Select", doc.form.children[0].id, 0)
    set_prop(doc, select.id, "options", ("SP", "RJ"))
    assert select.props == {"options": ["SP", "RJ"]}
    set_prop(doc, select.id, "value", "RJ")
    with pytest.raises(OperationError, match="value: 'MG' is not one of the options"):
        set_prop(doc, select.id, "value", "MG")
    assert select.props["value"] == "RJ"
    set_prop(doc, select.id, "options", ["RJ", "MG"])
    assert select.props == {"options": ["RJ", "MG"], "value": "RJ"}
    set_prop(doc, select.id, "options", ["SP"])
    assert select.props == {"options": ["SP"]}
    set_prop(doc, select.id, "value", "SP")
    set_prop(doc, select.id, "value", "")  # an empty field
    set_prop(doc, select.id, "options", [])
    assert select.props == {}
    with pytest.raises(OperationError, match="options: 'SP' is repeated"):
        set_prop(doc, select.id, "options", ["SP", "SP"])


def test_a_file_with_a_wrong_value_can_still_be_edited(make_doc):
    doc = make_doc([])
    select = add_component(doc, "Select", doc.form.children[0].id, 0)
    select.props = {"options": ["SP"], "value": "RJ"}
    set_prop(doc, select.id, "label", "State")
    assert select.props["label"] == "State"


# Layouts (spec 2026-12-26-layout-components)


@pytest.fixture
def tabs(make_doc):
    """Column("column1") with button1 and TabView("tabview1"), which has tab1 and tab2."""
    doc = make_doc(["button1"])
    return doc, add_component(doc, "TabView", doc.form.children[0].id, 1)


def test_a_new_tab_view_has_two_tabs(tabs):
    doc, view = tabs
    assert names(view) == ["tab1", "tab2"]
    assert [t.props for t in view.children] == [{"label": "Tab 1"}, {"label": "Tab 2"}]
    tab = add_component(doc, "Tab", view.id, 2)
    assert (tab.name, tab.props) == ("tab3", {"label": "Tab 3"})


def test_what_a_tab_view_takes(tabs):
    doc, view = tabs
    column = doc.form.children[0]
    tab, button = view.children[0], column.children[0]
    before = deepcopy(doc)
    with pytest.raises(OperationError, match="Button cannot be in a TabView"):
        add_component(doc, "Button", view.id, 0)
    with pytest.raises(OperationError, match="Button cannot be in a TabView"):
        move_components(doc, [button.id], view.id, 0)
    with pytest.raises(OperationError, match="Tab cannot be in a Column"):
        move_components(doc, [tab.id], column.id, 0)
    with pytest.raises(OperationError, match="Tab cannot be in a Column"):
        paste_components(doc, [tab], column.id, 0, keep_events=True)
    with pytest.raises(OperationError):
        wrap_components(doc, [tab.id], "Column")
    assert doc == before


def test_the_last_tab_stays(tabs):
    doc, view = tabs
    other = add_component(doc, "TabView", doc.form.id, 0)
    both = [t.id for t in view.children]
    with pytest.raises(OperationError, match="tabview1 must have a tab"):
        remove_components(doc, both)
    with pytest.raises(OperationError, match="tabview1 must have a tab"):
        move_components(doc, both, other.id, 0)
    move_components(doc, both, view.id, 0)  # the same place
    move_components(doc, both[:1], view.id, 2)
    assert names(view) == ["tab2", "tab1"]
    remove_components(doc, both[:1])
    assert names(view) == ["tab2"]
    remove_components(doc, [view.id])
    assert names(doc.form.children[1]) == ["button1"]


def test_wrap_in_tabs(tabs):
    doc, _ = tabs
    column = doc.form.children[0]
    view = wrap_components(doc, [column.children[0].id], "TabView")
    assert [names(t) for t in view.children] == [["button1"], []]


def test_properties_of_the_old_container_go_away(make_doc):
    doc = make_doc(["button1", "button2"])
    column = doc.form.children[0]
    button = column.children[0]
    with pytest.raises(OperationError, match="Button has no property 'column_span'"):
        set_prop(doc, button.id, "column_span", 2)
    grid = wrap_components(doc, [button.id], "Grid")
    set_prop(doc, button.id, "column_span", "2")
    set_prop(doc, button.id, "text", "OK")
    row = wrap_components(doc, [button.id], "Row")
    assert row.props == {"column_span": 2}  # it takes the place
    assert button.props == {"text": "OK"}
    (copy,) = paste_components(doc, [row], column.id, 0, keep_events=True)
    assert copy.props == {} and row.props == {"column_span": 2}
    move_components(doc, [row.id], grid.id, 0)
    assert row.props == {"column_span": 2}
    move_components(doc, [row.id], column.id, 0)
    assert row.props == {}


def test_add_at_a_point_of_a_stack(make_doc):
    doc = make_doc([])
    stack = add_component(doc, "Stack", doc.form.children[0].id, 0)
    label = add_component(doc, "Label", stack.id, 0, at=(30, 0))
    assert label.props == {"left": 30, "top": 0}  # 0 is not automatic


def test_place_in_a_stack(make_doc):
    doc = make_doc(["button1", "button2"])
    column = doc.form.children[0]
    first, second = column.children
    stack = add_component(doc, "Stack", column.id, 2)
    place_components(doc, [first.id, second.id], second.id, stack.id, (50, -9))
    assert first.props == {"left": 50, "top": 0}
    assert second.props == {"left": 70, "top": 20}
    first.props = {"right": 5, "top": 10}
    place_components(doc, [second.id, first.id], second.id, stack.id, (80, 40))  # 10, 20 more
    assert first.props == {"left": 10, "top": 30}
    assert second.props == {"left": 80, "top": 40}
    assert names(stack) == ["button1", "button2"]


@pytest.mark.parametrize(
    ("wanted", "direction", "place"),
    [
        ("tab2", "up", ("tabview1", 0)),
        ("tab2", "left", None),  # a tab only goes in a TabView
        ("tab2", "right", None),
        ("button1", "right", ("tab1", 0)),
        ("label1", "left", ("column1", 2)),  # out of the TabView too
    ],
)
def test_slot_towards_with_tabs(tabs, wanted, direction, place):
    doc, view = tabs
    add_component(doc, "Label", view.children[1].id, 0)
    by_id = {n.id: n.name for n in doc.iter_nodes()}
    found = slot_towards(doc, ids(doc, wanted), direction)
    assert (found and (by_id[found[0]], found[1])) == place


def test_open_tab(tabs):
    doc, view = tabs
    first, second = view.children
    assert open_tab(view, {}) is first
    set_prop(doc, view.id, "selected_index", 7)
    assert open_tab(view, {}) is second
    assert open_tab(view, {view.id: first.id}) is first
    assert open_tab(view, {view.id: "gone"}) is second
    found = slot_towards(doc, ids(doc, "button1"), "right", {view.id: first.id})
    assert found == (first.id, 0)
    view.children = []
    assert open_tab(view, {}) is None
    assert slot_towards(doc, ids(doc, "button1"), "right") is None


def test_columns_of_a_table(make_doc):
    doc = make_doc([])
    table = add_component(doc, "Table", doc.form.children[0].id, 0)
    set_prop(doc, table.id, "columns", [{"title": "Name"}])
    assert table.props == {"columns": [{"title": "Name"}]}
    with pytest.raises(OperationError, match="columns: a width must be"):
        set_prop(doc, table.id, "columns", [{"title": "Name", "width": 0}])
    set_prop(doc, table.id, "columns", [])
    assert table.props == {}


def test_names_reserved_in_a_dialog(make_doc):
    doc = make_doc(["a", "close"])
    button = doc.form.children[0].children[0]
    copied = deepcopy(doc.form.children[0].children[1])
    doc.form.children[0].children.pop()
    doc.form.type = "Dialog"
    with pytest.raises(OperationError, match="Invalid name 'show'"):
        rename_component(doc, button.id, "show")
    [pasted] = paste_components(doc, [copied], doc.form.children[0].id, 1, True)
    assert pasted.name == "close1"


def test_resize_sets_both_sizes(make_doc):
    doc = make_doc("a")
    button = add_component(doc, "Button", doc.form.id, 0)
    resize(doc, button.id, {"width": 120, "height": 40})
    assert (button.props["width"], button.props["height"]) == (120, 40)
    resize(doc, button.id, {"width": 90})
    assert (button.props["width"], button.props["height"]) == (90, 40)


def test_dates_of_a_date_picker(make_doc):
    doc = make_doc([])
    due = add_component(doc, "DatePicker", doc.form.children[0].id, 0)
    set_prop(doc, due.id, "value", "2026-12-31")
    with pytest.raises(OperationError, match="use YYYY-MM-DD"):
        set_prop(doc, due.id, "value", "31/12/2026")
    with pytest.raises(OperationError, match="before the min_date") as _:
        set_prop(doc, due.id, "min_date", "2026-06-01")
        set_prop(doc, due.id, "value", "2026-01-01")
    assert due.props == {"value": "2026-12-31", "min_date": "2026-06-01"}
    set_prop(doc, due.id, "max_date", "2026-07-01")  # and the value is out
    assert due.props == {"min_date": "2026-06-01", "max_date": "2026-07-01"}
    set_prop(doc, due.id, "min_date", "")
    set_prop(doc, due.id, "max_date", None)
    assert due.props == {}


def test_numbers_of_a_number_field(make_doc):
    doc = make_doc([])
    price = add_component(doc, "NumberField", doc.form.children[0].id, 0)
    set_prop(doc, price.id, "value", "10")
    with pytest.raises(OperationError, match="use a dot, such as 1234.50"):
        set_prop(doc, price.id, "value", "1,5")
    set_prop(doc, price.id, "max_value", "50")
    with pytest.raises(OperationError, match="50.5 is more than the max_value, 50"):
        set_prop(doc, price.id, "value", "50.5")
    assert price.props == {"value": "10", "max_value": "50"}
    set_prop(doc, price.id, "max_value", "9.99")  # and the value is out
    set_prop(doc, price.id, "min_value", "")
    assert price.props == {"max_value": "9.99"}


def test_where_menus_and_tool_bars_go(make_doc):
    doc = make_doc(["button1"])
    column = doc.form.children[0]
    menu = add_component(doc, "ContextMenu", column.id, 1, (3, 4))
    bar = add_component(doc, "MenuBar", column.id, 1)
    tools = add_component(doc, "ToolBar", *ops.home(doc, "ToolBar"))
    assert doc.form.children == [bar, menu, tools, column] and menu.props == {}
    with pytest.raises(OperationError, match="already has a MenuBar"):
        add_component(doc, "MenuBar", doc.form.id, 0)
    remove_components(doc, [column.id])
    assert ops.home(doc, "ContextMenu") == (doc.form.id, 3)


def test_the_status_bar_is_always_the_last(make_doc):
    doc = make_doc(["button1"])
    column = doc.form.children[0]
    bar = add_component(doc, "StatusBar", column.id, 0, (3, 4))
    [ready] = bar.children
    assert (ready.type, ready.props, bar.props) == ("Label", {"value": "Ready"}, {})
    row = add_component(doc, "Row", doc.form.id, 2)
    assert doc.form.children == [column, row, bar]
    move_components(doc, [bar.id], doc.form.id, 0)
    assert doc.form.children == [column, row, bar]
    [label] = paste_components(doc, [ready], doc.form.id, 3, True)
    assert doc.form.children == [column, row, label, bar]
    with pytest.raises(OperationError, match="already has a StatusBar"):
        add_component(doc, "StatusBar", doc.form.id, 0)
    with pytest.raises(OperationError, match="already has a StatusBar"):
        paste_components(doc, [bar], doc.form.id, 0, True)


def test_a_new_menu_has_an_item(make_doc):
    doc = make_doc([])
    bar = add_component(doc, "MenuBar", doc.form.id, 0)
    [menu] = bar.children
    [item] = menu.children
    assert (menu.type, menu.props) == ("Menu", {"text": "Menu 1"})
    assert (item.type, item.props) == ("MenuItem", {"text": "Item 1"})


def with_menu(doc):
    menu = add_component(doc, "ContextMenu", doc.form.id, 0)
    table = add_component(doc, "Table", doc.form.children[1].id, 0)
    set_prop(doc, table.id, "context_menu", menu.name)
    return menu, table


def test_the_name_of_a_context_menu_follows_it(make_doc):
    doc = make_doc(["button1"])
    menu, table = with_menu(doc)
    rename_component(doc, menu.id, "row_menu")
    assert table.props["context_menu"] == "row_menu"
    remove_components(doc, [menu.id])
    assert "context_menu" not in table.props


def test_paste_a_context_menu(make_doc):
    doc = make_doc(["button1"])
    menu, table = with_menu(doc)
    [copy, copied] = paste_components(doc, [menu, table], doc.form.id, 0, True)
    assert copied.props["context_menu"] == copy.name != menu.name
    assert table.props["context_menu"] == menu.name
    other = make_doc(["button1"])
    [copied] = paste_components(other, [table], other.form.id, 0, True)
    assert "context_menu" not in copied.props


@pytest.mark.parametrize(
    ("text", "value"),
    [("ctrl + shift+n", "Ctrl+Shift+N"), ("shift+ctrl+n", "Ctrl+Shift+N"), ("f2", "F2")],
)
def test_a_typed_shortcut(make_doc, text, value):
    doc = make_doc(["button1"])
    button = doc.form.children[0].children[0]
    set_prop(doc, button.id, "shortcut", text)
    assert button.props["shortcut"] == value
    with pytest.raises(OperationError, match="'super.n' is not a shortcut"):
        set_prop(doc, button.id, "shortcut", "super+n")


def test_who_has_the_shortcut(make_doc):
    doc = make_doc(["button1", "button2"])
    first, second = doc.form.children[0].children
    assert ops.shortcut_owner(doc, first.id) is None
    for node in (first, second):
        set_prop(doc, node.id, "shortcut", "F2")
    assert ops.shortcut_owner(doc, first.id) is second
