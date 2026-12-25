import asyncio
from types import SimpleNamespace

import pytest

from pydei.designer import ProjectError, RunConfig
from pydei.studio.run_dialog import RunDialog

DEMO = RunConfig("Demo", args="--demo 5", env={"DEBUG": "1"}, local_env=("KEY", "TOKEN"))
FILES = ["src/main.py", "tools/t.py"]


class Page:
    def __init__(self) -> None:
        self.dialogs = []

    def show_dialog(self, dialog) -> None:
        self.dialogs.append(dialog)

    def pop_dialog(self) -> None:
        self.dialogs.pop()

    def update(self) -> None:
        pass


@pytest.fixture
def opened():
    def show(configs=(DEMO,), values=None, selected=None, error=None):
        saved = []

        async def save(*args):
            if error:
                raise error
            saved.append(args)

        page = Page()
        values = values or {"Demo": {"KEY": "abc"}}
        dialog = RunDialog(page, list(configs), values, FILES, selected, save)
        dialog.show()
        return SimpleNamespace(page=page, dialog=dialog, saved=saved)

    return show


def type_in(field, text) -> None:
    field.value = text
    field.on_change(SimpleNamespace(control=field))


def press(handler) -> None:
    result = handler(None)
    if asyncio.iscoroutine(result):
        asyncio.run(result)


def test_save_without_changes(opened):
    o = opened()
    press(o.dialog.on_save)
    assert o.saved == [([DEMO], {"Demo": {"KEY": "abc"}}, {"Demo": "Demo"})]
    assert o.page.dialogs == []


def test_edit_the_selected_one(opened):
    o = opened([DEMO, RunConfig("Tool")], selected="Tool")
    assert o.dialog.name.value == "Tool"
    type_in(o.dialog.name, " Import ")
    type_in(o.dialog.args, "--x")
    type_in(o.dialog.folder, "data")
    o.dialog.file.value = "tools/t.py"
    o.dialog.file.on_select(SimpleNamespace(control=o.dialog.file))
    press(o.dialog.on_save)
    configs, _, renamed = o.saved[0]
    assert configs == [DEMO, RunConfig("Import", "tools/t.py", "--x", "data")]
    assert renamed["Tool"] == "Import"


def test_new_variables_are_local(opened):
    o = opened([RunConfig("Tool")])
    o.dialog.add_variable(None)
    o.dialog.add_variable(None)  # left empty: ignored
    row = o.dialog.rows[0]
    assert row.local.value and row.value.password
    type_in(row.name, "KEY")
    type_in(row.value, "s3cret")
    press(o.dialog.on_save)
    configs, values, _ = o.saved[0]
    assert configs == [RunConfig("Tool", local_env=("KEY",))]
    assert values == {"Tool": {"KEY": "s3cret"}}


def test_a_variable_becomes_shared_and_another_goes_away(opened):
    o = opened()
    debug, key, token = o.dialog.rows
    assert (debug.local.value, key.value.value, token.value.value) == (False, "abc", "")
    key.local.value = False
    key.local.on_change(SimpleNamespace(control=key.local))
    assert not key.value.password
    token.remove(None)
    press(o.dialog.on_save)
    configs, values, _ = o.saved[0]
    assert configs[0].env == {"DEBUG": "1", "KEY": "abc"}
    assert configs[0].local_env == ()
    assert values == {}


def test_repeated_variable_is_not_silently_lost(opened):
    o = opened([RunConfig("Tool", env={"A": "1"})])
    o.dialog.add_variable(None)
    row = o.dialog.rows[1]
    row.local.value = False
    row.local.on_change(SimpleNamespace(control=row.local))
    type_in(row.name, "A")
    press(o.dialog.on_save)
    assert o.saved == []
    assert "A" in o.dialog.error.value


def test_new_and_delete(opened):
    o = opened([], {"x": {}})
    assert not o.dialog.form.visible
    o.dialog.new(None)
    o.dialog.new(None)
    assert o.dialog.form.visible
    first, second = (d.name for d in o.dialog.drafts)
    assert first != second
    o.dialog.delete(None)
    press(o.dialog.on_save)
    assert o.saved[0][0] == [RunConfig(first)]


def test_errors_keep_the_dialog_open(opened):
    for error in (ProjectError("no good"), OSError("locked")):
        o = opened(error=error)
        type_in(o.dialog.args, "--typed")
        press(o.dialog.on_save)
        assert o.dialog.error.value == str(error)
        assert o.page.dialogs and o.dialog.args.value == "--typed"


def test_cancel_saves_nothing(opened):
    o = opened()
    o.dialog.delete(None)
    o.dialog.cancel(None)
    assert o.saved == [] and o.page.dialogs == []


def test_a_file_that_is_gone_is_still_shown(opened):
    o = opened([RunConfig("Old", "gone.py")])
    assert "gone.py" in [option.key for option in o.dialog.file.options]
