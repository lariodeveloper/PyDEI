import pytest

from pydei.designer import CodeEditError, FileOpError, create_form, create_project, ops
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
