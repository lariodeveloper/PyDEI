import os
from pathlib import Path

import pytest

from pydei.designer import create_form, create_project
from pydei.designer.files import (
    IgnoreRules,
    form_files,
    is_protected,
    list_tree,
    load_ignore,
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
    return create_project(tmp_path / "p", "app", runtime)


def _names(entries):
    return [e.path.name for e in entries]


def _find(entries, name):
    return next(e for e in entries if e.path.name == name)


def test_list_tree_hides_always_hidden_and_gitignored(project):
    root = project.root
    for folder in (".venv", ".git", "src/__pycache__"):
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
