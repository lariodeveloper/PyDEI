import os
from pathlib import Path

import pytest

from pydei.designer import create_form, create_project
from pydei.designer.files import (
    FileOpError,
    IgnoreRules,
    PartialDelete,
    check_name,
    count_files,
    create_file,
    create_folder,
    delete,
    delete_targets,
    form_files,
    is_protected,
    list_tree,
    load_ignore,
    move,
    rename,
)


@pytest.mark.parametrize(
    "lines, rel, is_dir, expected",
    [
        (["*.log"], "a.log", False, True),
        (["*.log"], "src/b.log", False, True),
        (["/build"], "build", True, True),
        (["/build"], "src/build", True, False),
        (["dist/"], "dist", True, True),
        (["dist/"], "dist", False, False),
        (["docs/*.md"], "docs/a.md", False, True),
        (["docs/*.md"], "x/docs/a.md", False, False),
        (["**/tmp"], "a/b/tmp", True, True),
        (["a/**/z"], "a/z", False, True),
        (["a/**/z"], "a/b/c/z", False, True),
        (["file?.txt"], "file1.txt", False, True),
        (["file?.txt"], "file10.txt", False, False),
        (["*.log", "!keep.log"], "keep.log", False, False),
        (["# *.py", "", "   "], "a.py", False, False),
        (["logs/**"], "logs/x/y.txt", False, True),
        (["a+b.txt"], "a+b.txt", False, True),
    ],
)
def test_ignore_rules(lines, rel, is_dir, expected):
    assert IgnoreRules(lines).ignored(rel, is_dir) is expected


def test_load_ignore_missing_file(tmp_path):
    assert load_ignore(tmp_path).ignored("x", False) is False


def test_load_ignore_bom_crlf_and_bad_bytes(tmp_path):  # Review focus 3
    (tmp_path / ".gitignore").write_bytes(b"\xef\xbb\xbf*.log\r\nbad\xff\r\n/out\r\n")
    rules = load_ignore(tmp_path)
    assert rules.ignored("a.log", False)
    assert rules.ignored("out", True)


@pytest.fixture
def project(tmp_path, runtime):
    project = create_project(tmp_path / "p", "app", runtime)
    (project.root / "README.md").write_text("# app\n", encoding="utf-8")
    (project.root / "src" / "models").mkdir()
    return project


def _names(entries):
    return [e.path.name for e in entries]


def _find(entries, name):
    return next(e for e in entries if e.path.name == name)


def test_list_tree_hides_always_hidden_and_gitignored(project):
    root = project.root
    for folder in (".venv", ".git", ".pytest_cache", ".ruff_cache", "src/__pycache__"):
        (root / folder).mkdir()
    (root / "uv.lock").write_text("")
    (root / ".gitignore").write_text("uv.lock\n", encoding="utf-8")
    tree = list_tree(root)
    assert not {".venv", ".git", "uv.lock"} & set(_names(tree))
    assert ".gitignore" in _names(tree)
    assert "__pycache__" not in _names(_find(tree, "src").children)


def test_list_tree_sorts_folders_first_case_insensitive(tmp_path):
    for name in ("b.py", "A.py"):
        (tmp_path / name).write_text("")
    for name in ("z", "M"):
        (tmp_path / name).mkdir()
    tree = list_tree(tmp_path)
    assert _names(tree) == ["M", "z", "A.py", "b.py"]
    assert [e.is_dir for e in tree] == [True, True, False, False]


def test_list_tree_marks_generated_ui_module(project):
    forms = _find(_find(list_tree(project.root), "src").children, "forms").children
    assert _find(forms, "main_window_ui.py").generated
    assert not _find(forms, "main_window.py").generated
    assert not _find(forms, "main_window.pydeiform").generated


def test_ui_module_without_form_is_not_generated(tmp_path):
    (tmp_path / "x_ui.py").write_text("")
    assert not list_tree(tmp_path)[0].generated


def test_list_tree_skips_unreadable_folder(tmp_path, monkeypatch):  # Review focus 2
    (tmp_path / "locked").mkdir()
    (tmp_path / "locked" / "a.py").write_text("")
    real = os.scandir

    def scandir(path):
        if Path(path).name == "locked":
            raise PermissionError(path)
        return real(path)

    monkeypatch.setattr(os, "scandir", scandir)
    tree = list_tree(tmp_path)
    assert _names(tree) == ["locked"] and tree[0].children == ()


def test_list_tree_does_not_follow_dir_links(tmp_path):  # Review focus 5
    try:
        os.symlink(tmp_path, tmp_path / "loop", target_is_directory=True)
    except OSError:
        pytest.skip("cannot create symlinks here")
    tree = list_tree(tmp_path)
    assert _find(tree, "loop").children == ()


def test_form_files(project):
    forms = project.root / "src" / "forms"
    trio = [forms / "main_window.pydeiform", forms / "main_window.py", forms / "main_window_ui.py"]
    for member in trio:
        assert form_files(member) == trio
    assert form_files(project.root / "src" / "main.py") == []
    (forms / "lonely_ui.py").write_text("")
    assert form_files(forms / "lonely_ui.py") == []


def test_form_files_lists_only_existing_members(project):
    forms = project.root / "src" / "forms"
    (forms / "main_window_ui.py").unlink()
    assert form_files(forms / "main_window.py") == [
        forms / "main_window.pydeiform",
        forms / "main_window.py",
    ]


def test_is_protected(project):
    root = project.root
    forms = root / "src" / "forms"
    create_form(forms, "other")
    for path in (
        root / "pyproject.toml",
        root / "src" / "main.py",
        forms / "main_window.pydeiform",
        forms / "main_window.py",
        forms / "main_window_ui.py",
        root / "src",
        forms,
    ):
        assert is_protected(project, path), path
    for path in (root / "README.md", forms / "other.py", forms / "other.pydeiform", root / "tests"):
        assert not is_protected(project, path), path


@pytest.mark.parametrize(
    "name, message",
    [
        ("", "Enter a name"),
        ("  ", "Enter a name"),
        ("a/b", "Names cannot contain / or \\"),
        (r"a\b", "Names cannot contain / or \\"),
        ("a:b", 'Names cannot contain < > : " | ? *'),
        ("a?", 'Names cannot contain < > : " | ? *'),
        ("CON", "CON is a reserved name on Windows"),
        ("nul.txt", "nul.txt is a reserved name on Windows"),
        ("a.", "Names cannot end with a space or a dot"),
        ("a ", "Names cannot end with a space or a dot"),
    ],
)
def test_check_name_rejects(tmp_path, name, message):
    with pytest.raises(FileOpError) as err:
        check_name(tmp_path, name)
    assert str(err.value) == message


def test_check_name_rejects_existing_case_insensitive(tmp_path):
    (tmp_path / "a.py").write_text("")
    with pytest.raises(FileOpError, match="A.py already exists"):
        check_name(tmp_path, "A.py")


def test_check_name_allows_case_only_rename(tmp_path):  # Review focus 1
    (tmp_path / "a.py").write_text("")
    check_name(tmp_path, "A.py", current=tmp_path / "a.py")


def test_create_file_and_folder(tmp_path):
    file = create_file(tmp_path, "notes.txt")
    folder = create_folder(tmp_path, "pkg")
    assert file == tmp_path / "notes.txt" and file.read_bytes() == b""
    assert folder == tmp_path / "pkg" and folder.is_dir()


def test_create_refuses_existing(tmp_path):
    create_folder(tmp_path, "pkg")
    with pytest.raises(FileOpError, match="pkg already exists"):
        create_file(tmp_path, "pkg")


def test_create_file_rejects_pydeiform(tmp_path):
    with pytest.raises(FileOpError) as err:
        create_file(tmp_path, "x.pydeiform")
    assert str(err.value) == "Use File → New Form to create forms"


def _names_on_disk(folder):
    return sorted(p.name for p in folder.iterdir())


def test_rename_file(project):
    new = rename(project, project.root / "README.md", "notes.md")
    assert new == project.root / "notes.md" and new.read_text() == "# app\n"


def test_rename_case_only(project):  # Review focus 1
    folder = project.root / "src" / "models"
    (folder / "a.py").write_text("x = 1\n")
    rename(project, folder / "a.py", "A.py")
    assert _names_on_disk(folder) == ["A.py"]


def test_rename_refuses_form_members(project):
    forms = project.root / "src" / "forms"
    create_form(forms, "other")
    for name in ("other.pydeiform", "other.py", "other_ui.py"):
        with pytest.raises(FileOpError) as err:
            rename(project, forms / name, "x.py")
        assert str(err.value) == "This file is renamed with its form"


def test_rename_refuses_protected(project):
    for path in (project.root / "src" / "main.py", project.root / "src"):
        with pytest.raises(FileOpError) as err:
            rename(project, path, "x")
        message = (
            f"{path.name} is needed to run the project and cannot be moved, renamed or deleted"
        )
        assert str(err.value) == message


def test_rename_validates_new_name(project):
    with pytest.raises(FileOpError, match="Enter a name"):
        rename(project, project.root / "README.md", "")


def test_delete_targets_form_trio(project):
    forms = project.root / "src" / "forms"
    create_form(forms, "other")
    expected = [forms / "other.pydeiform", forms / "other.py", forms / "other_ui.py"]
    assert delete_targets(project, forms / "other_ui.py") == expected
    assert delete_targets(project, project.root / "README.md") == [project.root / "README.md"]


def test_delete_uses_trash_and_returns_paths(project):
    forms = project.root / "src" / "forms"
    create_form(forms, "other")
    trashed = []
    deleted = delete(project, forms / "other.py", trash=trashed.append)
    assert deleted == [forms / "other.pydeiform", forms / "other.py", forms / "other_ui.py"]
    assert trashed == [str(p) for p in deleted]


def test_delete_refuses_protected(project):
    with pytest.raises(FileOpError, match="needed to run the project"):
        delete(project, project.root / "pyproject.toml", trash=lambda p: None)


def test_count_files(tmp_path):
    (tmp_path / "a" / "b").mkdir(parents=True)
    for rel in ("x", "a/y", "a/b/z"):
        (tmp_path / rel).write_text("")
    assert count_files(tmp_path) == 3


def test_missing_path_raises(project):  # Review focus 4
    gone = project.root / "gone.py"
    with pytest.raises(FileOpError) as err:
        rename(project, gone, "x.py")
    assert str(err.value) == "gone.py no longer exists"
    with pytest.raises(FileOpError, match="gone.py no longer exists"):
        delete(project, gone, trash=lambda p: None)


def test_count_files_does_not_follow_junctions(tmp_path):  # final review 1
    _winapi = pytest.importorskip("_winapi")
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x.txt").write_text("")
    try:
        _winapi.CreateJunction(str(tmp_path), str(tmp_path / "a" / "loop"))
    except OSError:
        pytest.skip("cannot create junctions here")
    assert count_files(tmp_path) == 1


def test_rename_rejects_pydeiform(project):  # final review 3
    with pytest.raises(FileOpError) as err:
        rename(project, project.root / "README.md", "y.pydeiform")
    assert str(err.value) == "Use File → New Form to create forms"


def test_load_ignore_unreadable_file(tmp_path, monkeypatch):  # final review 8
    (tmp_path / ".gitignore").write_text("*.log\n")

    def fail(*args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "read_text", fail)
    assert load_ignore(tmp_path).ignored("a.log", False) is False


def test_count_files_skips_unreadable_folder(tmp_path, monkeypatch):
    (tmp_path / "locked").mkdir()
    (tmp_path / "locked" / "a.py").write_text("")
    (tmp_path / "b.py").write_text("")
    real = os.scandir

    def scandir(path):
        if Path(path).name == "locked":
            raise PermissionError(path)
        return real(path)

    monkeypatch.setattr(os, "scandir", scandir)
    assert count_files(tmp_path) == 1


@pytest.mark.parametrize("good", [0, 1])
def test_delete_that_stops_half_way(project, good):
    form = create_form(project.main_form.parent, "login")
    done = []

    def trash(path):
        if len(done) == good:
            raise OSError("in use")
        done.append(path)

    with pytest.raises(PartialDelete if good else OSError) as error:
        delete(project, form, trash)
    if good:
        assert error.value.deleted == [form]
        assert str(error.value) == "Could not delete login.py, login_ui.py: in use"


# Move (spec 2026-12-26-session-explorer)


@pytest.fixture
def movable(project):
    root = project.root
    for folder in ("src/a", "src/b"):
        (root / folder).mkdir()
    (root / "src" / "a" / "x.py").write_text("x", "utf-8")
    return root


def test_move_file_and_folder(project, movable):
    a, b = movable / "src" / "a", movable / "src" / "b"
    assert move(project, a / "x.py", b) == [(a / "x.py", b / "x.py")]
    assert (b / "x.py").read_text("utf-8") == "x"
    assert move(project, b, a) == [(b, a / "b")]
    assert (a / "b" / "x.py").exists() and not b.exists()


def test_move_takes_the_whole_form(project, movable):
    form = create_form(movable / "src" / "a", "other")
    target = movable / "src" / "b"
    moved = move(project, form.with_name("other.py"), target)
    assert [new.name for _, new in moved] == ["other.pydeiform", "other.py", "other_ui.py"]
    assert form_files(target / "other.py") and not form.exists()


def test_form_goes_back_when_one_file_cannot_move(project, movable, monkeypatch):
    form = create_form(movable / "src" / "a", "other")
    real = Path.rename

    def rename_but_code(self, target):
        if self.name == "other.py":
            raise PermissionError("in use")
        return real(self, target)

    monkeypatch.setattr(Path, "rename", rename_but_code)
    with pytest.raises(PermissionError):
        move(project, form, movable / "src" / "b")
    assert len(form_files(form)) == 3
    assert list((movable / "src" / "b").iterdir()) == []


def test_move_refusals(project, movable, tmp_path):
    a, b = movable / "src" / "a", movable / "src" / "b"
    (b / "X.py").write_text("", "utf-8")
    (a / "in").mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    for path, folder, message in [
        (a / "x.py", b, "already exists"),
        (a / "x.py", a, "already in"),
        (a, a / "in", "into itself"),
        (a, a, "into itself"),
        (a / "x.py", outside, "inside the project"),
        (a / "x.py", b / "X.py", "not a folder"),
        (movable / "src" / "main.py", b, "needed to run"),
        (a / "gone.py", b, "no longer exists"),
    ]:
        with pytest.raises(FileOpError, match=message):
            move(project, path, folder)
    assert (a / "x.py").exists()
