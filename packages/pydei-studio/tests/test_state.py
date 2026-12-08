import pytest

from pydei.designer import CodeEditError, create_project, ops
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


def test_create_event_handler(state):
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    name = state.create_event_handler(btn.id, "on_click", is_async=True)
    assert name == "on_button1_click"
    assert not state.dirty
    code = state.form_path.with_name("main_window.py").read_text(encoding="utf-8")
    assert "async def on_button1_click(self, event):" in code


def test_create_event_handler_with_custom_name(state):
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    assert state.create_event_handler(btn.id, "on_click", False, "save_clicked") == "save_clicked"


def test_create_event_handler_keeps_binding_when_code_edit_fails(state):
    col = state.doc.form.children[0]
    btn = state.apply(ops.add_component, "Button", col.id, 0)
    state.form_path.with_name("main_window.py").unlink()  # Review focus 5
    with pytest.raises(CodeEditError):
        state.create_event_handler(btn.id, "on_click", is_async=False)
    assert btn.events == {"on_click": "on_button1_click"} and not state.dirty
    assert not state.form_path.with_name("main_window.py").exists()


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
