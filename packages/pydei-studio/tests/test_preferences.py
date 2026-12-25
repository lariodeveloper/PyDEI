"""The Studio's preferences: one file each, so two open Studios don't undo each other."""

from pydei.studio.breakpoints import Breakpoints
from pydei.studio.preferences import Preferences


def test_each_preference_survives_another_studio(tmp_path):
    one, two = Preferences(tmp_path / "new"), Preferences(tmp_path / "new")
    assert one.get("theme") is None
    one.set("theme", "dark")
    two.set("panel_height", "200.0")
    two.set("breakpoints:C:\\ação", "{}")  # any text is a key
    assert (two.get("theme"), one.get("panel_height")) == ("dark", "200.0")
    assert one.get("breakpoints:C:\\ação") == "{}"
    assert one.get("breakpoints:C:\\other") is None


def test_unusable_folder_or_file_is_no_preference(tmp_path):
    blocked = tmp_path / "file"
    blocked.write_text("", "utf-8")
    prefs = Preferences(blocked)
    prefs.set("theme", "dark")  # not saved, and no error
    assert prefs.get("theme") is None
    prefs = Preferences(tmp_path / "ok")
    prefs.set("theme", "dark")
    next((tmp_path / "ok").iterdir()).write_bytes(b"\xff\xfe\xff")
    assert prefs.get("theme") is None


def test_two_studios_on_the_same_project(tmp_path):
    a, b, c = (tmp_path / name for name in ("a.py", "b.py", "c.py"))
    prefs = Preferences(tmp_path / "prefs")
    first = Breakpoints(tmp_path)
    first.set(a, [1])
    first.set(c, [9])
    first.save(prefs)
    second = Breakpoints(tmp_path)
    second.restore(prefs)
    first.set(a, [1, 2])
    first.save(prefs)
    second.set(b, [5])
    second.set(c, [])
    second.save(prefs)
    first.save(prefs)  # nothing new here: the other one's changes stay
    after = Breakpoints(tmp_path)
    after.restore(prefs)
    assert after.files == {a: [1, 2], b: [5]}
