"""Object Inspector (spec 2026-12-24-inspector-redesign)."""

import asyncio
from types import SimpleNamespace

import flet as ft
import pytest

from pydei.core import get_spec
from pydei.designer import FormMethods, create_form, create_project, ops
from pydei.studio.environment import find_runtime_dir
from pydei.studio.inspector import Inspector
from pydei.studio.state import StudioState
from pydei.studio.strings import TEXT


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "app", "app", find_runtime_dir())
    s = StudioState(project)
    s.open_form(project.main_form)
    return s


@pytest.fixture
def inspector(state):
    return Inspector(state, None)


def add(state, type_name):
    node = state.apply(ops.add_component, type_name, state.doc.form.children[0].id, 0)
    state.select(node.id)
    return node


def write(field, text):
    field.on_focus(None)
    field.value = text
    field.on_blur(None)


def bold(inspector, name):
    return inspector.titles[name].weight == ft.FontWeight.BOLD


def test_nothing_selected(inspector):
    assert inspector.editors == {}


def test_one_editor_per_type(state, inspector):
    add(state, "Label")
    kinds = {name: type(editor) for name, editor in inspector.editors.items()}
    assert {k for k in kinds if "." not in k} == {
        "name",
        *(p.name for p in get_spec("Label").props),
    }
    assert kinds["value"] is kinds["size"] is kinds["bgcolor"] is kinds["margin"] is ft.TextField
    assert kinds["bold"] is ft.Switch
    assert kinds["text_align"] is ft.Dropdown
    state.select(state.doc.form.children[0].id)
    assert type(inspector.editors["alignment"]) is ft.Dropdown


def test_changed_value_is_bold_and_can_be_restored(state, inspector):
    label = add(state, "Label")
    assert not bold(inspector, "size") and not inspector.restore["size"].visible
    write(inspector.editors["size"], "20")
    assert label.props["size"] == 20
    assert bold(inspector, "size") and inspector.restore["size"].visible
    inspector.restore["size"].on_click(None)
    assert "size" not in label.props
    assert inspector.editors["size"].value == "14"
    assert not bold(inspector, "size") and not inspector.restore["size"].visible


def test_steps_of_a_number(state, inspector):
    label = add(state, "Label")
    less, more = inspector.steps["size"]
    more.on_click(None)
    more.on_click(None)
    less.on_click(None)
    assert label.props["size"] == 15
    assert inspector.editors["size"].value == "15"
    write(inspector.editors["size"], "0")
    less.on_click(None)
    assert label.props["size"] == 0  # a negative size breaks the layout


def test_automatic_is_an_empty_field(state, inspector):
    label = add(state, "Label")
    width = inspector.editors["width"]
    assert width.value == "" and width.hint_text == "auto"
    assert inspector.editors["size"].hint_text is None
    less, more = inspector.steps["width"]
    less.on_click(None)
    assert "width" not in label.props
    more.on_click(None)
    assert label.props["width"] == 1
    write(width, "")
    assert "width" not in label.props


def test_minimum_of_the_steps(state, inspector):
    field = add(state, "TextField")
    write(inspector.editors["max_length"], "1")
    inspector.steps["max_length"][0].on_click(None)
    assert field.props["max_length"] == 1


def test_sides_are_written_as_text(state, inspector):
    label = add(state, "Label")
    write(inspector.editors["margin"], "top 4, left 8")
    assert label.props["margin"] == {"top": 4, "left": 8}
    assert inspector.editors["margin"].value == "top 4, left 8"
    write(inspector.editors["margin"], "4 4")
    assert "left 8, top 4" in inspector.editors["margin"].error


def test_switch_and_list(state, inspector):
    label = add(state, "Label")
    inspector.editors["bold"].value = True
    inspector.editors["bold"].on_change(None)
    assert label.props["bold"] is True
    column = state.doc.form.children[0]
    state.select(column.id)
    inspector.editors["alignment"].value = "center"
    inspector.editors["alignment"].on_select(None)
    assert column.props["alignment"] == "center"


def test_invalid_number_shows_an_error(state, inspector):
    label = add(state, "Label")
    field = inspector.editors["size"]
    write(field, "big")
    assert "size" not in label.props
    assert field.error and field.value == "big"
    write(field, " 020 ")
    assert label.props["size"] == 20
    assert field.error is None and field.value == "20"


def test_editors_are_kept_while_the_component_is_the_same(state, inspector):
    add(state, "Label")
    field = inspector.editors["value"]
    write(inspector.editors["size"], "20")
    assert inspector.editors["value"] is field
    add(state, "Label")
    assert inspector.editors["value"] is not field


def test_pending_text_survives_other_changes(state, inspector):
    label = add(state, "Label")
    inspector.editors["value"].value = "typing"  # not applied yet
    state.apply(ops.set_prop, label.id, "size", 20)
    assert inspector.editors["value"].value == "typing"


def test_focus_is_typing(state, inspector):
    add(state, "Label")
    inspector.editors["value"].on_focus(None)
    assert state.typing
    state.apply(ops.set_prop, state.selected_id, "size", 20)
    assert state.typing  # still in the field
    inspector.editors["value"].on_blur(None)
    assert not state.typing


def test_late_blur_edits_the_old_component(state, inspector):
    first = add(state, "Label")
    field = inspector.editors["value"]
    field.value = "first"
    second = add(state, "Label")
    field.on_blur(None)
    assert first.props["value"] == "first"
    assert "value" not in second.props


def test_late_blur_after_the_form_closed(state, inspector):
    add(state, "Label")
    field = inspector.editors["value"]
    field.value = "late"
    state.close_form()
    field.on_blur(None)
    assert inspector.editors == {}


def test_rename(state, inspector):
    label = add(state, "Label")
    write(inspector.editors["name"], "title")
    assert label.name == "title"
    write(inspector.editors["name"], "not valid")
    assert label.name == "title" and inspector.editors["name"].error
    state.select(state.doc.form.id)
    asked = []
    inspector.on_rename = lambda *args: asked.append(args)
    write(inspector.editors["name"], "home")
    assert asked == [(state.doc.form.id, "home")]


def test_collapsed_category_stays_collapsed(state, inspector):
    add(state, "Label")
    inspector.toggle("Typography")
    assert "size" not in inspector.editors and "value" in inspector.editors
    add(state, "Label")
    assert "size" not in inspector.editors
    inspector.toggle("Typography")
    assert "size" in inspector.editors


def test_event_opens_its_method(state):
    opened = []

    async def on_event_method(*args):
        opened.append(args)

    inspector = Inspector(state, on_event_method)
    button = add(state, "Button")
    state.apply(ops.set_event, button.id, "on_click", "go")
    asyncio.run(inspector.event_buttons["on_click"].on_click(None))
    assert opened == [(button.id, "on_click", "go", False)]


def search(inspector, text):
    inspector.search.value = text
    inspector.search.on_change(None)


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("max", {"max_width", "max_height", "max_lines"}),
        ("max W", {"max_width"}),
        ("accessib", {"semantics_label"}),
        ("nothing", set()),
    ],
)
def test_search_properties(state, inspector, text, found):
    add(state, "Label")
    inspector.toggle("Layout")  # a collapsed group is searched too
    search(inspector, text)
    assert set(inspector.editors) == found


def test_search_stays_with_another_component(state, inspector):
    add(state, "Label")
    search(inspector, "width")
    add(state, "Button")
    assert set(inspector.editors) == {"width", "min_width", "max_width"}
    inspector.search.on_focus(None)
    assert state.typing
    inspector.clear_search()
    assert "name" in inspector.editors


def picked(monkeypatch, name, *answers):
    """Make a dialog give these answers. Before the editors are built. Returns what it showed."""
    asked, answers = [], list(answers)

    async def pick(page, current, **kind):
        asked.append(current)
        return answers.pop(0)

    monkeypatch.setattr(f"pydei.studio.inspector.{name}", pick)
    return asked


def press(button):
    asyncio.run(button.on_click(SimpleNamespace(page=None)))


def test_color_picker(state, inspector, monkeypatch):
    asked = picked(monkeypatch, "pick_color", "primary", None, "")
    label = add(state, "Label")
    press(inspector.pickers["bgcolor"])
    assert label.props["bgcolor"] == "primary"
    assert inspector.editors["bgcolor"].value == "primary"
    press(inspector.pickers["bgcolor"])  # cancelled
    assert label.props["bgcolor"] == "primary"
    press(inspector.pickers["bgcolor"])  # automatic
    assert "bgcolor" not in label.props and not state.typing
    assert asked == [None, "primary", "primary"]


def test_font_picker(state, inspector, monkeypatch):
    picked(monkeypatch, "pick_font", "Consolas")
    label = add(state, "Label")
    press(inspector.pickers["font_family"])
    assert label.props["font_family"] == "Consolas"


def test_form_closed_while_a_picker_is_open(state, inspector, monkeypatch):
    async def pick(page, current):
        assert state.typing  # Delete must not reach the form
        ops.remove_components(state.doc, [label.id])
        return "primary"

    monkeypatch.setattr("pydei.studio.inspector.pick_color", pick)
    label = add(state, "Label")
    press(inspector.pickers["bgcolor"])
    assert "bgcolor" not in label.props


def test_each_side(state, inspector):
    label = add(state, "Label")
    write(inspector.editors["margin.left"], "8")
    assert label.props["margin"] == {"left": 8}
    assert inspector.editors["margin"].value == "left 8"
    write(inspector.editors["margin.top"], "x")
    assert "top" in inspector.editors["margin.top"].error
    write(inspector.editors["margin"], "3")
    assert inspector.editors["margin.right"].value == "3"


def test_open_sides_stay_open(state, inspector):
    add(state, "Label")
    inspector.pickers["margin"].on_click(None)
    assert inspector._open_sides == {"margin"}
    add(state, "Button")
    assert inspector.editors["padding.left"].value == ""  # automatic
    assert inspector._open_sides == {"margin"}
    inspector.pickers["margin"].on_click(None)
    assert inspector._open_sides == set()


def test_undo_replaces_the_fields(state, inspector):
    """A focused Flutter field undoes its own text too: it must not write it back."""
    label = add(state, "Label")
    old = inspector.editors["value"]
    old.on_focus(None)
    old.value = "new"
    old.on_submit(None)
    assert not inspector.editing_text()
    state.undo()
    assert inspector.editors["value"].value == "Label"
    old.value = "ne"  # what Flutter leaves in the old field
    old.on_blur(None)
    assert ops.find_node(state.doc, label.id).props == {}


def test_editing_text(state, inspector):
    add(state, "Label")
    assert not inspector.editing_text()
    field = inspector.editors["value"]
    field.on_focus(None)
    assert not inspector.editing_text()
    field.value = "x"
    assert inspector.editing_text()
    field.on_blur(None)
    assert not inspector.editing_text()
    inspector.search.on_focus(None)
    assert inspector.editing_text()
    inspector.search.on_blur(None)
    state.typing = True  # a dialog
    assert inspector.editing_text()


# Several components (spec 2026-12-25-copy-paste)


def add_two(state, first, second):
    nodes = [add(state, first), add(state, second)]
    state.toggle(nodes[0].id)
    return nodes


def test_common_properties(state, inspector):
    add_two(state, "Label", "Button")
    label, button = ({p.name for p in get_spec(t).props} for t in ("Label", "Button"))
    shown = {name for name in inspector.editors if "." not in name}
    assert shown == label & button and "width" in shown and "name" not in shown
    assert inspector.event_buttons == {}
    state.select(state.selected_id)
    assert "name" in inspector.editors


def test_different_values_are_mixed(state, inspector):
    label, button = add_two(state, "Label", "Button")
    state.apply(ops.set_prop, label.id, "width", 100)
    width = inspector.editors["width"]
    assert width.value == "" and width.hint_text == "mixed" and bold(inspector, "width")
    write(width, "80")
    assert label.props["width"] == button.props["width"] == 80
    assert width.value == "80" and width.hint_text == "auto"
    state.undo()
    assert "width" not in ops.find_node(state.doc, button.id).props
    assert ops.find_node(state.doc, label.id).props["width"] == 100


def test_pending_text_is_not_lost_when_it_is_mixed(state, inspector):
    label, _ = add_two(state, "Label", "Label")
    state.apply(ops.set_prop, label.id, "value", "a")
    write(inspector.editors["value"], "")  # untouched: both keep their texts
    assert label.props["value"] == "a"


def test_each_one_starts_from_its_own_value(state, inspector):
    label, button = add_two(state, "Label", "Button")
    state.apply(ops.set_prop, label.id, "size", 20)
    more, less = inspector.steps["size"][1], inspector.steps["size"][0]
    less.on_click(None)
    assert label.props["size"] == 19 and "size" not in button.props  # nothing below automatic
    more.on_click(None)
    assert label.props["size"] == 20 and button.props["size"] == 1
    state.apply(ops.set_prop, label.id, "margin", 4)
    left = inspector.editors["margin.left"]
    assert left.value == "" and left.hint_text == "mixed"
    write(left, "9")
    assert label.props["margin"] == {"left": 9, "top": 4, "right": 4, "bottom": 4}
    assert button.props["margin"] == {"left": 9}
    inspector.restore["margin"].on_click(None)
    assert "margin" not in label.props and "margin" not in button.props


def test_mixed_switch_and_list(state, inspector):
    label, other = add_two(state, "Label", "Label")
    state.apply(ops.set_prop, label.id, "bold", True)
    state.apply(ops.set_prop, label.id, "text_align", "end")
    switch, align = inspector.editors["bold"], inspector.editors["text_align"]
    assert switch.value is False and inspector.titles["bold"].value == "bold (mixed)"
    assert align.value is None and align.hint_text == "mixed"
    switch.value = True
    switch.on_change(None)
    assert other.props["bold"] is True and inspector.titles["bold"].value == "bold"


def test_invalid_for_one_changes_none(state, inspector):
    label, button = add_two(state, "Label", "Button")
    write(inspector.editors["size"], "0")  # a Button's size is at least 1
    assert inspector.editors["size"].error
    assert label.props == {} and button.props == {}


def test_mixed_color_picker(state, inspector, monkeypatch):
    asked = picked(monkeypatch, "pick_color", "error")
    label, button = add_two(state, "Label", "Button")
    state.apply(ops.set_prop, label.id, "color", "primary")
    press(inspector.pickers["color"])
    assert asked == [None]
    assert label.props["color"] == button.props["color"] == "error"


@pytest.mark.parametrize("kind", ["Select", "RadioGroup"])
def test_options_and_value(state, inspector, monkeypatch, kind):
    asked = picked(monkeypatch, "pick_options", ["SP", "RJ"], None, ["RJ"], ["MG"])
    select = add(state, kind)
    button, value = inspector.editors["options"], inspector.editors["value"]
    assert button.content == "0 options" and value.options == []
    press(button)
    assert select.props["options"] == ["SP", "RJ"] and button.content == "2 options"
    assert [o.key for o in value.options] == ["SP", "RJ"]
    value.value = "RJ"
    value.on_select(None)
    assert select.props["value"] == "RJ"
    press(button)  # cancelled
    press(button)
    assert value.value == "RJ"
    press(button)
    assert "value" not in select.props and value.value is None
    assert asked == [(), ["SP", "RJ"], ["SP", "RJ"], ["RJ"]]


def test_series_of_a_chart(state, inspector, monkeypatch):
    picked(monkeypatch, "pick_options", ["Income"])
    chart = add(state, "Chart")
    press(inspector.editors["series"])
    assert chart.props["series"] == ["Income"]
    assert inspector.editors["series"].content == "1 series"


def test_two_selects(state, inspector):
    first, second = add_two(state, "Select", "Select")
    state.apply(ops.set_prop, first.id, "options", ["SP"])
    assert inspector.editors["options"].content == "mixed"
    write(inspector.editors["value"], "SP")  # each one has its options
    assert "not one of the options" in inspector.editors["value"].error
    assert "value" not in first.props


def test_image_picker(state, inspector, monkeypatch):
    added = []
    inspector.on_file_added = lambda: added.append(True)

    async def pick(page, current, root):
        assert root == state.project.root
        return "logo.png"

    monkeypatch.setattr("pydei.studio.inspector.pick_image", pick)
    image = add(state, "Image")
    press(inspector.pickers["src"])
    assert image.props["src"] == "logo.png" and added


def test_properties_from_the_container(state, inspector):
    label = add(state, "Label")
    assert "column_span" not in inspector.editors
    state.wrap("Grid")
    state.select(label.id)
    inspector.steps["column_span"][1].on_click(None)
    assert label.props == {"column_span": 2} and bold(inspector, "column_span")
    names = list(inspector.editors)
    assert names.index("column_span") < names.index("width")
    state.wrap("Stack")
    state.select(label.id)
    assert "column_span" not in inspector.editors
    write(inspector.editors["left"], "0")
    assert label.props == {"left": 0} and inspector.editors["top"].hint_text == "auto"


def test_columns_of_a_table(state, inspector, monkeypatch):
    picked(monkeypatch, "pick_columns", [{"title": "Name"}])
    table = add(state, "Table")
    button = inspector.editors["columns"]
    assert button.content == "0 columns"
    press(button)
    assert table.props["columns"] == [{"title": "Name"}] and button.content == "1 columns"


def test_event_menu(state, inspector):
    button = add(state, "Button")
    calls = []
    inspector.on_rename_method = calls.append
    inspector.on_unbind = lambda *args: calls.append(args)
    inspector.methods = FormMethods({"go", "helper"}, ["go"], True)
    inspector.refresh()

    def items():
        found = inspector.event_menus["on_click"].items
        return {i.content: i for i in found if i.content}

    assert list(items()) == ["go", TEXT["new_method"], TEXT["rename_method"], TEXT["unbind"]]
    assert items()[TEXT["unbind"]].disabled and items()[TEXT["rename_method"]].disabled
    items()["go"].on_click(None)
    assert button.events == {"on_click": "go"} and items()["go"].icon
    items()[TEXT["rename_method"]].on_click(None)
    items()[TEXT["unbind"]].on_click(None)
    assert calls == ["go", (button.id, "on_click")]


@pytest.mark.parametrize(("complete", "label"), [(True, "create"), (False, "open")])
def test_event_with_a_missing_method(state, inspector, complete, label):
    button = add(state, "Button")
    state.apply(ops.set_event, button.id, "on_click", "gone")
    assert inspector.event_buttons["on_click"].content == TEXT["open"]  # not known yet
    inspector.methods = FormMethods(set(), [], complete)
    inspector.refresh()
    assert inspector.event_buttons["on_click"].content == TEXT[label]
    missing = inspector.event_menus["on_click"].tooltip == TEXT["method_missing"]
    assert missing is complete


def test_dates(state, inspector, monkeypatch):
    asked = picked(monkeypatch, "pick_date", "2026-12-31", None, "2026-01-01")
    due = add(state, "DatePicker")
    value = inspector.editors["value"]
    assert value.hint_text == TEXT["date_format"]
    press(inspector.pickers["value"])
    assert due.props["value"] == value.value == "2026-12-31"
    press(inspector.pickers["value"])  # cancelled
    write(inspector.editors["min_date"], "2026-06-01")
    press(inspector.pickers["value"])
    assert "before the min_date" in value.error and due.props["value"] == "2026-12-31"
    assert asked == [None, "2026-12-31", "2026-12-31"]
    write(value, "31/12/2026")
    assert "YYYY-MM-DD" in value.error
    write(value, "")
    assert "value" not in due.props


def test_the_mask_of_a_text_field(state, inspector, monkeypatch):
    picked(monkeypatch, "pick_mask", "00000-000", "")
    field = add(state, "TextField")
    press(inspector.pickers["mask"])
    assert field.props["mask"] == inspector.editors["mask"].value == "00000-000"
    write(inspector.editors["mask"], "99-99")
    assert "'9' cannot be in a mask" in inspector.editors["mask"].error
    press(inspector.pickers["mask"])
    assert "mask" not in field.props


def test_choose_the_form_of_a_view(state, inspector):
    folder = state.form_path.parent
    create_form(folder, "people")
    create_form(folder, "ask", "Dialog")
    view = add(state, "FormView")
    editor = inspector.editors["form"]
    assert [option.text for option in editor.options] == [TEXT["form_from_code"], "people"]
    editor.value = "people"
    editor.on_select(None)
    assert view.props["form"] == "people"
    state.apply(ops.set_prop, view.id, "form", "gone")  # its file was deleted
    assert editor.value == "gone" and editor.options[-1].key == "gone"
    editor.value = editor.options[0].key
    editor.on_select(None)
    assert "form" not in view.props and editor.value == editor.options[0].key


def test_choose_a_context_menu(state, inspector):
    table = add(state, "Table")
    state.add("ContextMenu")
    state.select(table.id)
    editor = inspector.editors["context_menu"]
    assert [option.text for option in editor.options] == [TEXT["no_menu"], "contextmenu1"]
    editor.value = "contextmenu1"
    editor.on_select(None)
    assert table.props["context_menu"] == "contextmenu1"


def test_an_icon_and_a_shortcut(state, inspector, monkeypatch):
    picked(monkeypatch, "pick_icon", "add")
    picked(monkeypatch, "pick_shortcut", "Ctrl+N")
    first = add(state, "Button")
    press(inspector.pickers["icon"])
    press(inspector.pickers["shortcut"])
    assert (first.props["icon"], first.props["shortcut"]) == ("add", "Ctrl+N")
    assert inspector.editors["shortcut"].helper is None
    second = add(state, "Button")
    write(inspector.editors["shortcut"], "ctrl + n")
    assert second.props["shortcut"] == inspector.editors["shortcut"].value == "Ctrl+N"
    assert inspector.editors["shortcut"].helper == TEXT["shortcut_taken"].format(name=first.name)
    write(inspector.editors["shortcut"], "Ctrl+C")
    assert "Windows already uses" in inspector.editors["shortcut"].error


def test_show_the_events(state, inspector):
    state.select(state.doc.form.id)
    inspector.show_events()
    assert inspector._tabs.selected_index == 1
    first, second = add(state, "Button"), add(state, "Button")
    state.select(first.id)
    assert inspector._tabs.selected_index == 0
    state.toggle(second.id)
    inspector.show_events()  # two components have no events in sight
    state.select(None)
    inspector.show_events()
