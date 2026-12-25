import pytest

from pydei.designer import FileOpError, create_form, create_project, ops
from pydei.studio.environment import find_runtime_dir
from pydei.studio.state import StudioState


@pytest.fixture
def state(tmp_path):
    project = create_project(tmp_path / "Meu App", "app", find_runtime_dir())  # Review focus 2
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
        state.apply(ops.remove_component, state.doc.form.id)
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


def test_new_form(state):
    path = state.new_form("about")
    assert path.name == "about.pydeiform" and state.form_path == path


def test_delete_selected_removes_component(state):
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    state.select(btn.id)
    state.delete_selected()
    assert col.children == [] and state.selected_id is None


def test_delete_selected_is_ignored_while_typing(state):
    # Delete pressed inside a text field edits the text; it must not remove the component.
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    state.select(btn.id)
    state.typing = True
    state.delete_selected()
    assert col.children == [btn] and state.selected_id == btn.id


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
    state.apply(ops.move_component, button.id, row.id, 0)
    state.apply(ops.rename_component, button.id, "ok_button")
    state.apply(ops.set_prop, button.id, "margin", {"left": 8})
    state.bind_event(button.id, "on_click", "on_ok")
    state.select(row.id)
    state.delete_selected()
    final = state.doc.model_dump()
    steps = 0
    while state.can_undo:
        state.undo()
        steps += 1
    assert steps == 7 and state.dirty  # the event saved the form
    while state.can_redo:
        state.redo()
    assert state.doc.model_dump() == final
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
        state.apply(ops.set_prop, label.id, "size", size)
    now[0] += 2
    state.apply(ops.set_prop, label.id, "size", 18)
    state.apply(ops.set_prop, label.id, "width", 9)
    sizes = []
    for _ in range(3):
        state.undo()
        sizes.append(ops.find_node(state.doc, label.id).props.get("size"))
    assert sizes == [18, 17, None]


def test_quick_number_after_reopening_is_undone(state, monkeypatch):
    monkeypatch.setattr("pydei.studio.state.monotonic", lambda: 0.0)
    label = state.apply(ops.add_component, "Label", column(state).id, 0)
    state.apply(ops.set_prop, label.id, "size", 15)
    state.save()
    state.open_form(state.form_path)
    state.apply(ops.set_prop, label.id, "size", 16)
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
