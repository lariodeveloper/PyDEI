import pytest

from pydei.designer import ProjectError, RunConfig
from pydei.studio.preferences import Preferences
from pydei.studio.run_targets import RunTargets
from pydei.studio.runner import AppRunner

DEMO = RunConfig("Demo", args="--demo 5", env={"DEBUG": "1"}, local_env=("KEY", "TOKEN"))


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    (root / "pyproject.toml").write_text("[tool.pydei]\n", "utf-8")
    return root


@pytest.fixture
def open_targets(tmp_path, root):
    """The targets as a Studio that has just opened the project sees them."""

    def open_project():
        targets = RunTargets(root, Preferences(tmp_path / "prefs"))
        targets.reload()
        return targets

    return open_project


def test_main_script_by_default(root, open_targets):
    main = root / "src" / "main.py"
    assert open_targets().current([main, root / "b.py"]) == main
    assert open_targets().current([]) == main


def test_choices_are_remembered(root, open_targets):
    main, tool = root / "src" / "main.py", root / "tools" / "t.py"
    open_targets().choose(tool)
    assert open_targets().current([main, tool]) == tool
    assert open_targets().current([main]) == main  # the file is gone
    targets = open_targets()
    targets.save([DEMO], {}, {})
    targets.choose(DEMO)
    assert open_targets().current([main, tool]) == DEMO
    targets.save([], {}, {})
    assert open_targets().current([main, tool]) == main


def test_a_renamed_configuration_stays_chosen(root, open_targets):
    targets = open_targets()
    targets.save([DEMO], {}, {})
    targets.choose(DEMO)
    new = RunConfig("New")
    targets.save([new], {}, {"Demo": "New"})
    assert targets.current([]) == new
    assert open_targets().current([]) == new


def test_local_values_stay_out_of_the_project(root, open_targets):
    open_targets().save([DEMO], {"Demo": {"KEY": "s3cret"}}, {})
    assert "s3cret" not in (root / "pyproject.toml").read_text("utf-8")
    assert open_targets().values == {"Demo": {"KEY": "s3cret"}}


def test_damaged_local_values_are_ignored(tmp_path, root, open_targets):
    prefs = Preferences(tmp_path / "prefs")
    for text in ("{", "[]", '{"Demo": 1}', '{"Demo": {"KEY": 1}}'):
        prefs.set(f"run_env:{root}", text)
        assert open_targets().values == {}


def test_a_refused_save_changes_nothing(root, open_targets):
    targets = open_targets()
    targets.save([DEMO], {"Demo": {"KEY": "1"}}, {})
    with pytest.raises(ProjectError):
        targets.save([RunConfig("")], {}, {})
    assert targets.configs == [DEMO]
    assert open_targets().values == {"Demo": {"KEY": "1"}}


def test_apply_a_configuration(root, open_targets):
    targets = open_targets()
    targets.save([DEMO], {"Demo": {"KEY": "abc"}}, {})
    runner = AppRunner(root, root)
    assert targets.apply(runner, DEMO) == ["TOKEN"]  # no value on this computer
    assert (runner.script, runner.args) == ("src/main.py", ["--demo", "5"])
    assert runner.env == {"DEBUG": "1", "KEY": "abc"}
    assert runner.folder is None
    targets.apply(runner, RunConfig("x", file="t.py", folder="data"))
    assert (runner.script, runner.folder) == ("t.py", root / "data")


def test_apply_a_file_clears_the_rest(root, open_targets):
    targets, runner = open_targets(), AppRunner(root, root)
    targets.apply(runner, RunConfig("x", args="1", folder="data", env={"A": "1"}))
    assert targets.apply(runner, root / "tools" / "t.py") == []
    assert (runner.script, runner.args, runner.env) == ("tools/t.py", [], {})
    assert runner.folder is None


def test_a_renamed_file_stays_chosen(root, open_targets):
    old, new = root / "src" / "a.py", root / "src" / "b.py"
    targets = open_targets()
    targets.choose(old)
    targets.moved(root / "src" / "c.py", new)
    assert targets.current([old, new]) == old
    targets.moved(old, new)
    assert open_targets().current([old, new]) == new
