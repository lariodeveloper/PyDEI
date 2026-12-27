from copy import deepcopy

import pytest

from pydei.designer import FileOpError, create_form, create_project, ops
from pydei.studio.environment import find_runtime_dir
from pydei.studio.state import StudioState
from pydei.studio.strings import TEXT


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "Meu App", "app", find_runtime_dir())  # Review focus 2
    (project.root / "README.md").write_text("# app\n", encoding="utf-8")
    s = StudioState(project)
    s.open_form(project.main_form)
    return s


def test_apply_marks_dirty_and_notifies(state):
    calls = []
    state.listeners.append(lambda: calls.append(1))
    col = state.doc.form.children[0]
    state.apply(ops.add_component, "Button", col.id, 0)
    assert state.dirty and calls


def test_failed_operation_keeps_state(state):
    with pytest.raises(ops.OperationError):
        state.apply(ops.remove_components, [state.doc.form.id])
    assert not state.dirty


def test_save_writes_form_and_ui(state):
    col = state.doc.form.children[0]
    state.apply(ops.add_component, "Label", col.id, 0)
    state.save()
    assert not state.dirty
    ui = state.form_path.with_name("main_window_ui.py").read_text(encoding="utf-8")
    assert "label1: Label" in ui


def test_select_notifies(state):
    calls = []
    state.listeners.append(lambda: calls.append(state.selected_id))
    state.select(state.doc.form.id)
    assert calls == [state.doc.form.id]


def test_bind_event_saves_once(state):
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    state.bind_event(btn.id, "on_click", "on_button1_click")
    assert btn.events == {"on_click": "on_button1_click"} and not state.dirty
    state.apply(ops.rename_component, btn.id, "ok_button")
    state.bind_event(btn.id, "on_click", "on_button1_click")  # unchanged: no save
    assert state.dirty


def test_a_chart_needs_its_library(state):
    errors = []
    state.on_error = errors.append
    state.add("Chart")
    assert errors == [TEXT["chart_needs_library"]] and state.selected
    config = state.project.root / "pyproject.toml"
    text = config.read_text("utf-8")
    config.write_text(
        text.replace("dependencies = [", 'dependencies = ["flet-charts>=1.1.4", '), "utf-8"
    )
    state.add("Chart")
    assert len(errors) == 1


def test_new_form(state):
    path = state.new_form("about")
    assert path.name == "about.pydeiform" and state.form_path == path


def test_delete_selected_removes_component(state):
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    state.select(btn.id)
    state.delete_selected()
    assert col.children == [] and state.selected_id is None


def test_delete_selected_ignores_form_and_empty_selection(state):
    state.delete_selected()
    state.select(state.doc.form.id)
    state.delete_selected()
    assert state.doc.form.children and state.selected_id == state.doc.form.id


def test_close_form(state):
    calls = []
    state.listeners.append(lambda: calls.append(1))
    state.dirty = True
    state.close_form()
    assert state.doc is None and state.form_path is None and state.selected_id is None
    assert not state.dirty and calls


def _extra_form(state):
    """A form outside the protected src/forms folder, open in the designer."""
    path = create_form(state.project.root / "src" / "extra", "other")
    state.open_form(path)
    return path


def test_rename_folder_moves_open_form(state):
    _extra_form(state)
    state.rename_path(state.project.root / "src" / "extra", "screens")
    assert state.form_path == state.project.root / "src" / "screens" / "other.pydeiform"
    assert state.form_path.is_file()


def test_rename_folder_with_unsaved_form_refuses(state):
    _extra_form(state)
    state.dirty = True
    with pytest.raises(FileOpError, match="Save the form first"):
        state.rename_path(state.project.root / "src" / "extra", "screens")
    assert (state.project.root / "src" / "extra").is_dir()


def test_rename_other_file_keeps_form(state):
    path = _extra_form(state)
    state.rename_path(state.project.root / "README.md", "notes.md")
    assert state.form_path == path


def test_delete_open_form_closes_it(state):
    path = _extra_form(state)
    deleted = state.delete_path(path.with_suffix(".py"), trash=lambda p: None)
    assert path in deleted and state.doc is None


def test_delete_folder_with_open_form_closes_it(state):
    _extra_form(state)
    state.delete_path(state.project.root / "src" / "extra", trash=lambda p: None)
    assert state.doc is None


def test_delete_other_file_keeps_form(state):
    path = _extra_form(state)
    state.delete_path(state.project.root / "README.md", trash=lambda p: None)
    assert state.form_path == path


def test_would_lose_changes(state):  # final review 5
    path = _extra_form(state)
    folder = path.parent
    assert not state.would_lose_changes([path])
    state.dirty = True
    assert state.would_lose_changes([path])
    assert state.would_lose_changes([folder])
    assert not state.would_lose_changes([state.project.root / "README.md"])


def column(state):
    return state.doc.form.children[0]


def test_undo_every_operation(state):
    """RF-008: undoing everything gives the original file back."""
    original = state.form_path.read_bytes()
    row = state.apply(ops.add_component, "Row", column(state).id, 0)
    button = state.apply(ops.add_component, "Button", column(state).id, 1)
    state.apply(ops.move_components, [button.id], row.id, 0)
    state.apply(ops.rename_component, button.id, "ok_button")
    state.apply(ops.set_prop, button.id, "margin", {"left": 8})
    state.bind_event(button.id, "on_click", "on_ok")
    state.select(row.id)
    state.delete_selected()
    final = deepcopy(state.doc)
    steps = 0
    while state.can_undo:
        state.undo()
        steps += 1
    assert steps == 7 and state.dirty  # the event saved the form
    while state.can_redo:
        state.redo()
    assert deepcopy(state.doc) == final
    while state.can_undo:
        state.undo()
    state.save()
    assert state.form_path.read_bytes() == original


def test_undo_restores_the_selection(state):
    button = state.apply(ops.add_component, "Button", column(state).id, 0)
    state.select(button.id)
    state.delete_selected()
    assert state.selected_id is None
    state.undo()
    assert state.selected_id == button.id
    state.undo()
    assert state.selected_id is None
    state.redo()
    assert state.selected_id == button.id


def test_dirty_compares_with_the_saved_form(state):
    label = state.apply(ops.add_component, "Label", column(state).id, 0)
    state.save()
    state.apply(ops.set_prop, label.id, "value", "x")
    state.apply(ops.set_prop, label.id, "value", "Label")  # back by hand
    assert not state.dirty
    state.undo()
    assert state.dirty
    state.undo()
    assert not state.dirty
    state.undo()  # before the save
    assert state.dirty
    state.redo()
    assert not state.dirty


def test_new_change_discards_redo_and_no_change_is_no_step(state):
    label = state.apply(ops.add_component, "Label", column(state).id, 0)
    state.apply(ops.set_prop, label.id, "value", "a")
    state.undo()
    state.apply(ops.set_prop, label.id, "value", "Label")  # it already is
    assert state.can_redo
    state.apply(ops.set_prop, label.id, "value", "b")
    assert not state.can_redo
    state.redo()  # nothing to do
    assert ops.find_node(state.doc, label.id).props == {"value": "b"}


def test_quick_number_steps_are_one(state, monkeypatch):
    now = [0.0]
    monkeypatch.setattr("pydei.studio.state.monotonic", lambda: now[0])
    label = state.apply(ops.add_component, "Label", column(state).id, 0)
    for size in (15, 16, 17):
        now[0] += 0.5
        state.apply(ops.set_props, "size", {label.id: size})
    now[0] += 2
    state.apply(ops.set_props, "size", {label.id: 18})
    state.apply(ops.set_props, "width", {label.id: 9})
    sizes = []
    for _ in range(3):
        state.undo()
        sizes.append(ops.find_node(state.doc, label.id).props.get("size"))
    assert sizes == [18, 17, None]


def test_quick_number_after_reopening_is_undone(state, monkeypatch):
    monkeypatch.setattr("pydei.studio.state.monotonic", lambda: 0.0)
    label = state.apply(ops.add_component, "Label", column(state).id, 0)
    state.apply(ops.set_props, "size", {label.id: 15})
    state.save()
    state.open_form(state.form_path)
    state.apply(ops.set_props, "size", {label.id: 16})
    assert state.can_undo


def test_text_and_switches_are_not_joined(state):
    label = state.apply(ops.add_component, "Label", column(state).id, 0)
    for value in (True, False):
        state.apply(ops.set_prop, label.id, "bold", value)
    for value in ("a", "b"):
        state.apply(ops.set_prop, label.id, "value", value)
    state.undo()
    assert ops.find_node(state.doc, label.id).props == {"value": "a"}
    state.undo()
    state.undo()
    assert ops.find_node(state.doc, label.id).props == {"bold": True}


def test_undo_tells_which_methods_stay(state):
    button = state.apply(ops.add_component, "Button", column(state).id, 0)
    state.bind_event(button.id, "on_click", "on_ok")
    assert state.undo() == ["on_ok"]
    assert state.undo() == []


def test_history_is_of_one_form_and_limited(state):
    label = state.apply(ops.add_component, "Label", column(state).id, 0)
    for i in range(120):
        state.apply(ops.set_prop, label.id, "value", str(i))
    steps = 0
    while state.can_undo:
        state.undo()
        steps += 1
    assert steps == 100
    state.new_form("about")
    assert not state.can_undo and not state.can_redo
    state.undo()
    assert not state.dirty
    state.apply(ops.add_component, "Label", column(state).id, 0)
    state.close_form()
    assert not state.can_undo
    state.undo()


# Several components (spec 2026-12-25-copy-paste)


@pytest.fixture
def nodes(state):
    """column1 > button1, row1 > (button2, button3), label1; by name."""
    parent = column(state)
    state.apply(ops.add_component, "Button", parent.id, 0)
    row = state.apply(ops.add_component, "Row", parent.id, 1)
    state.apply(ops.add_component, "Button", row.id, 0)
    state.apply(ops.add_component, "Button", row.id, 1)
    state.apply(ops.add_component, "Label", parent.id, 2)
    state.save()
    return {n.name: n for n in state.doc.iter_nodes()}


def pick(state, nodes, *names):
    state.select(None)
    for name in names:
        state.toggle(nodes[name].id)


def outline(node):
    """The names of the form as nested lists."""
    return [node.name, *(outline(c) if c.children else c.name for c in node.children)]


def chosen(state):
    return [ops.find_node(state.doc, i).name for i in state.selected]


BEFORE = ["column1", "button1", ["row1", "button2", "button3"], "label1"]


def test_toggle(state, nodes):
    pick(state, nodes, "button1", "label1")
    assert chosen(state) == ["button1", "label1"] and state.selected_id == nodes["label1"].id
    state.toggle(nodes["button1"].id)
    assert chosen(state) == ["label1"]


def test_the_form_is_selected_alone(state, nodes):
    pick(state, nodes, "button1", "main_window")
    assert chosen(state) == ["main_window"]
    state.toggle(nodes["label1"].id)
    assert chosen(state) == ["label1"]


def test_select_a_range(state, nodes):
    state.select(nodes["button3"].id)
    state.select_to(nodes["button1"].id)
    assert chosen(state) == ["button1", "row1", "button2", "button3"]
    state.select_to(nodes["label1"].id)  # from the same start
    assert chosen(state) == ["button3", "label1"]
    state.select_to(nodes["main_window"].id)
    assert "main_window" not in chosen(state)
    state.select(None)
    state.select_to(nodes["button1"].id)
    assert chosen(state) == ["button1"]


def test_delete_the_selection(state, nodes):
    pick(state, nodes, "label1", "button2", "row1")
    state.delete_selected()
    assert outline(column(state)) == ["column1", "button1"] and state.selected == []
    state.undo()
    assert outline(column(state)) == BEFORE and chosen(state) == ["label1", "button2", "row1"]


def test_paste_twice_is_side_by_side(state, nodes):
    pick(state, nodes, "row1")
    state.copy()
    state.paste()
    assert chosen(state) == ["row2"]
    state.paste()
    assert [c.name for c in column(state).children] == ["button1", "row1", "row2", "row3", "label1"]
    state.undo()
    state.undo()
    assert outline(column(state)) == BEFORE and not state.dirty


@pytest.mark.parametrize(
    ("target", "after"),
    [
        ("row1", ["column1", "button1", ["row1", "button2", "button3", "label2"], "label1"]),
        ("button2", ["column1", "button1", ["row1", "button2", "label2", "button3"], "label1"]),
        ("column1", [*BEFORE, "label2"]),
    ],
)
def test_where_it_pastes(state, nodes, target, after):
    pick(state, nodes, "label1")
    state.copy()
    pick(state, nodes, target)
    state.paste()
    assert outline(column(state)) == after


@pytest.mark.parametrize("target", [(), ("main_window",)])
def test_paste_at_the_end_of_the_form(state, nodes, target):
    pick(state, nodes, "label1")
    state.copy()
    pick(state, nodes, *target)
    state.paste()
    assert [c.name for c in state.doc.form.children] == ["column1", "label2"]


def test_cut_and_paste_keeps_name_and_event(state, nodes):
    state.bind_event(nodes["button1"].id, "on_click", "on_ok")
    pick(state, nodes, "button1")
    state.cut()
    assert "button1" not in str(outline(column(state)))
    pick(state, nodes, "row1")
    state.paste()
    (pasted,) = [n for n in state.doc.iter_nodes() if n.name == "button1"]
    assert pasted.events == {"on_click": "on_ok"}
    state.undo()
    state.undo()
    assert outline(column(state)) == BEFORE


def test_row_of_buttons_into_another_form(state, nodes):
    state.bind_event(nodes["button2"].id, "on_click", "on_ok")
    pick(state, nodes, "row1")
    state.copy()
    state.new_form("about")
    before = state.form_path.read_bytes()
    state.apply(ops.add_component, "Button", column(state).id, 0)
    state.apply(ops.rename_component, column(state).children[0].id, "button2")
    state.select(column(state).id)
    state.paste()
    assert outline(column(state)) == ["column1", "button2", ["row1", "button1", "button3"]]
    assert all(n.events == {} for n in state.doc.iter_nodes())
    state.save()
    while state.can_undo:
        state.undo()
    state.save()
    assert state.form_path.read_bytes() == before


def test_duplicate_keeps_what_was_copied(state, nodes):
    pick(state, nodes, "label1")
    state.copy()
    pick(state, nodes, "button3", "button2")
    state.duplicate()
    row = column(state).children[1]
    assert outline(row) == ["row1", "button2", "button3", "button4", "button5"]
    assert chosen(state) == ["button4", "button5"]
    state.paste()
    assert outline(row)[-1] == "label2"
    state.undo()
    state.undo()
    assert outline(column(state)) == BEFORE


def test_wrap_the_selection(state, nodes):
    pick(state, nodes, "label1", "button1")
    assert state.can_wrap
    state.wrap("Column")
    assert outline(column(state)) == [
        "column1",
        ["column2", "button1", "label1"],
        ["row1", "button2", "button3"],
    ]
    assert chosen(state) == ["column2"]
    state.undo()
    assert outline(column(state)) == BEFORE and chosen(state) == ["label1", "button1"]
    pick(state, nodes, "label1", "button2")
    assert not state.can_wrap


def test_nothing_to_copy_or_paste(state, nodes):
    state.paste()
    pick(state, nodes, "main_window")
    for action in (state.copy, state.cut, state.duplicate, state.paste, state.delete_selected):
        action()
    assert not state.can_paste and not state.dirty
    state.close_form()
    for action in (state.copy, state.cut, state.duplicate, state.paste, state.delete_selected):
        action()
    assert not state.can_wrap


# Keyboard (spec 2026-12-26-keyboard-designer)


def press(state, *keys, extend=False):
    for key in keys:
        state.navigate(key, extend)
    return chosen(state)


def visible(state):
    return [n.name for n in state.visible()]


def test_arrows_follow_the_tree(state, nodes):
    state.select(None)
    assert press(state, "down") == ["main_window"]
    assert press(state, "up") == ["main_window"]
    assert press(state, "down", "down", "down", "down") == ["button2"]
    assert press(state, "end") == ["label1"] and press(state, "down") == ["label1"]
    assert press(state, "home") == ["main_window"]


def test_left_and_right_close_and_open(state, nodes):
    pick(state, nodes, "row1")
    assert press(state, "left") == ["row1"]
    assert visible(state) == ["main_window", "column1", "button1", "row1", "label1"]
    assert press(state, "down") == ["label1"] and press(state, "up") == ["row1"]
    assert press(state, "right") == ["row1"] and "button2" in visible(state)
    assert press(state, "right") == ["button2"] and press(state, "right") == ["button2"]
    assert press(state, "left") == ["row1"]
    assert press(state, "left", "left") == ["column1"]
    assert press(state, "left", "left", "left") == ["main_window"]  # it does not close
    assert visible(state) == ["main_window", "column1"]


def test_extend_the_selection(state, nodes):
    pick(state, nodes, "button2")
    assert press(state, "down", extend=True) == ["button2", "button3"]
    assert press(state, "down", extend=True) == ["button2", "button3", "label1"]
    assert press(state, "up", "up", "up", extend=True) == ["row1", "button2"]
    assert press(state, "down") == ["button2"]  # from where the selection ends


def test_a_selected_component_is_always_visible(state, nodes):
    pick(state, nodes, "button2")
    state.toggle_collapsed(nodes["row1"].id)
    assert chosen(state) == ["row1"] and "button2" not in visible(state)
    state.select(nodes["button3"].id)
    assert "button2" in visible(state)
    pick(state, nodes, "row1")
    state.toggle_collapsed(nodes["row1"].id)
    pick(state, nodes, "button1")
    state.select_to(nodes["label1"].id)  # what is closed is not in the range
    assert chosen(state) == ["button1", "row1", "label1"]


def test_arrows_after_a_delete(state, nodes):
    pick(state, nodes, "button2")
    state.delete_selected()
    assert press(state, "down") == ["button3"]  # what took its place
    state.delete_selected()
    assert press(state, "up") == ["row1"]  # nothing did: its container
    state.undo()
    assert chosen(state) == ["button3"] and press(state, "down") == ["label1"]
    state.close_form()
    state.navigate("down", False)
    state.move("up")
    state.add("Label")


def test_move_with_the_keyboard(state, nodes):
    pick(state, nodes, "label1")
    state.move("down")
    assert outline(column(state)) == BEFORE and not state.dirty
    state.toggle_collapsed(nodes["row1"].id)
    state.move("right")
    assert outline(column(state)) == [
        "column1",
        "button1",
        ["row1", "button2", "button3", "label1"],
    ]
    assert "label1" in visible(state)
    state.move("up")
    state.move("left")
    for _ in range(3):
        state.undo()
    assert outline(column(state)) == BEFORE and chosen(state) == ["label1"]


def test_add_next_to_the_selection(state, nodes):
    pick(state, nodes, "row1")
    state.copy()
    state.add("Button")  # inside, although it is what was copied
    state.add("Label")
    row = column(state).children[1]
    assert outline(row) == ["row1", "button2", "button3", "button4", "label2"]
    assert chosen(state) == ["label2"]
    state.select(None)
    state.add("Row")
    assert [c.name for c in state.doc.form.children] == ["column1", "row2"]


# Tabs (spec 2026-12-26-layout-components)


@pytest.fixture
def view(state):
    state.add("TabView")
    return ops.find_node(state.doc, state.selected_id)


def test_what_is_added_to_a_tab_view_goes_to_the_open_tab(state, view):
    first, second = view.children
    state.select(second.id)
    state.select(view.id)
    state.add("Label")
    assert outline(second) == ["tab2", "label1"]
    state.select(view.id)
    state.add("Tab")
    assert [t.name for t in view.children] == ["tab1", "tab2", "tab3"]


def test_paste_a_tab(state, view):
    errors = []
    state.on_error = errors.append
    state.select(view.children[0].id)
    state.copy()
    state.paste()
    assert [t.name for t in view.children] == ["tab1", "tab3", "tab2"]
    state.select(state.doc.form.id)
    state.paste()
    assert errors == ["Tab cannot be in a Form"]


def test_the_last_tab_cannot_be_deleted(state, view):
    errors = []
    state.on_error = errors.append
    state.select(view.children[0].id)
    state.delete_selected()
    last = view.children[0]
    state.select(last.id)
    state.delete_selected()
    state.cut()
    assert view.children == [last] and state.selected == [last.id]
    assert errors == ["tabview1 must have a tab"] * 2


def test_undo_shows_the_tab_of_what_changed(state, view):
    first, second = view.children
    state.select(second.id)
    state.add("Label")
    state.select(first.id)
    assert state.shown_tabs == {view.id: first.id}
    state.undo()
    assert state.shown_tabs == {view.id: second.id}


def test_move_into_the_open_tab(state, view):
    state.select(view.children[1].id)
    state.select(view.id)
    state.select(state.doc.form.id)
    state.add("Label")
    label = state.selected_id
    state.move("right")
    assert outline(view.children[1]) == ["tab2", "label1"]
    state.move("left")
    assert ops.find_parent(state.doc, label)[0] is state.doc.form


def test_new_dialog(state):
    state.new_form("edit_customer", "Dialog")
    assert state.doc.form.type == "Dialog"
    assert [c.name for c in state.doc.form.children] == ["column1", "row1"]
