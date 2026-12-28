import sys
from pathlib import Path

import pytest

from pydei.studio.tabs import TabSet

ROOT = Path("C:/proj") if sys.platform == "win32" else Path("/proj")
A, B, C = ROOT / "a.py", ROOT / "b.py", ROOT / "c.py"


def _paths(tabs: TabSet) -> list[Path]:
    return [t.path for t in tabs.tabs]


def test_open_creates_preview_and_activates():
    tabs = TabSet()
    tab, replaced = tabs.open(A)
    assert tab.preview and tabs.active is tab and replaced is None


def test_second_preview_replaces_first():
    tabs = TabSet()
    first, _ = tabs.open(A)
    tab, replaced = tabs.open(B)
    assert replaced is first and _paths(tabs) == [B] and tabs.active is tab


def test_open_existing_activates_it():
    tabs = TabSet()
    tabs.open(A, preview=False)
    tabs.open(B, preview=False)
    tab, replaced = tabs.open(A)
    assert tabs.active is tab and tab.path == A and replaced is None and len(tabs.tabs) == 2


def test_open_existing_pinned_request_pins_preview():
    tabs = TabSet()
    tab, _ = tabs.open(A)
    tabs.open(A, preview=False)
    assert not tab.preview


@pytest.mark.skipif(sys.platform != "win32", reason="Windows paths ignore case")
def test_open_existing_with_other_case():  # Review focus 3
    tabs = TabSet()
    tabs.open(ROOT / "main.py", preview=False)
    tab, _ = tabs.open(ROOT / "Main.py")
    assert len(tabs.tabs) == 1 and tab.path == ROOT / "main.py"


def test_open_pinned_does_not_replace_preview():
    tabs = TabSet()
    tabs.open(A)
    tab, replaced = tabs.open(B, preview=False)
    assert replaced is None and _paths(tabs) == [A, B] and not tab.preview


def test_editing_pins():
    tabs = TabSet()
    tab, _ = tabs.open(A)
    tabs.set_dirty(A, True)
    assert tab.dirty and not tab.preview
    tabs.set_dirty(A, False)
    assert not tab.dirty and not tab.preview
    tabs.open(B)
    assert _paths(tabs) == [A, B]


def test_pin():
    tabs = TabSet()
    tab, _ = tabs.open(A)
    tabs.pin(A)
    assert not tab.preview


def test_new_tab_goes_after_active():
    tabs = TabSet()
    tabs.open(A, preview=False)
    tabs.open(B, preview=False)
    tabs.open(A)
    tabs.open(C, preview=False)
    assert _paths(tabs) == [A, C, B]


def test_close_activates_right_then_left():
    tabs = TabSet()
    for p in (A, B, C):
        tabs.open(p, preview=False)
    tabs.open(B)
    assert tabs.close(B).path == C
    assert tabs.close(C).path == A


def test_close_inactive_keeps_active():
    tabs = TabSet()
    for p in (A, B):
        tabs.open(p, preview=False)
    assert tabs.close(A).path == B and tabs.active.path == B


def test_close_last_returns_none():
    tabs = TabSet()
    tabs.open(A)
    assert tabs.close(A) is None and tabs.active is None


def test_rename_file_and_folder():
    tabs = TabSet()
    inner = ROOT / "pkg" / "m.py"
    for p in (A, inner):
        tabs.open(p, preview=False)
    assert tabs.rename(A, ROOT / "z.py") == [(A, ROOT / "z.py")]
    assert tabs.rename(ROOT / "pkg", ROOT / "lib") == [(inner, ROOT / "lib" / "m.py")]
    assert _paths(tabs) == [ROOT / "z.py", ROOT / "lib" / "m.py"]


def test_remove_file_and_folder():
    tabs = TabSet()
    inner = ROOT / "pkg" / "m.py"
    for p in (A, B, inner):
        tabs.open(p, preview=False)
    removed = tabs.remove([A, ROOT / "pkg"])
    assert [t.path for t in removed] == [A, inner]
    assert _paths(tabs) == [B] and tabs.active.path == B


def test_dirty_tabs_only_dirty():  # Review focus 1
    tabs = TabSet()
    for p in (A, B):
        tabs.open(p, preview=False)
    tabs.set_dirty(B, True)
    assert [t.path for t in tabs.dirty_tabs()] == [B]


def test_find_missing():
    assert TabSet().find(A) is None


def test_same_names_are_told_apart_by_the_folder():
    tabs = TabSet()
    root = Path("C:/bills/src")
    names = ("services/users.py", "forms/users.py", "db/models/user.py", "old/models/user.py")
    paths = [root / name for name in names] + [root / "main.py"]
    for path in paths:
        tabs.open(path, preview=False)
    folders = [tabs.folder_of(tab) for tab in tabs.tabs]
    assert folders == ["services", "forms", "db/models", "old/models", ""]
    tabs.close(paths[1])
    assert tabs.folder_of(tabs.tabs[0]) == ""
