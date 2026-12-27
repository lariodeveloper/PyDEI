"""Problems store (spec 2026-12-13-diagnostics)."""

from pathlib import Path

from pydei.studio.problems import Problem, Problems, reveal_length, summary, uri_path

U = "file:///C:/p/a.py"
V = "file:///C:/p/b.py"


def d(l1, c1, l2, c2, sev, msg):
    diagnostic = {
        "range": {"start": {"line": l1, "character": c1}, "end": {"line": l2, "character": c2}},
        "message": msg,
        "source": "pyflakes",
    }
    if sev is not None:
        diagnostic["severity"] = sev
    return diagnostic


def test_set_and_counts():
    problems = Problems()
    found = [d(0, 0, 0, 1, 1, "e"), d(1, 0, 1, 1, 2, "w"), d(2, 0, 2, 1, None, "n")]
    assert problems.set(U, found) is True
    assert problems.counts(U) == (2, 1)
    assert problems.set(U, found) is False


def test_of_converts_positions():
    problems = Problems()
    problems.set(U, [d(3, 4, 5, 6, 1, "undefined name 'y'")])
    p = problems.of(U)[0]
    assert (p.line, p.column, p.end_line, p.end_column) == (3, 4, 5, 6)
    assert p.severity == 1 and p.message == "undefined name 'y'"
    assert p.path == uri_path(U)


def test_all_is_sorted():
    problems = Problems()
    problems.set(V, [d(1, 0, 1, 1, 1, "b1")])
    problems.set(U, [d(5, 0, 5, 1, 1, "a5"), d(2, 3, 2, 4, 1, "a2c3"), d(2, 1, 2, 2, 1, "a2c1")])
    assert [p.message for p in problems.all()] == ["a2c1", "a2c3", "a5", "b1"]


def test_clear_one_and_all():
    problems = Problems()
    problems.set(U, [d(0, 0, 0, 1, 1, "a")])
    problems.set(V, [d(0, 0, 0, 1, 1, "b")])
    assert problems.clear(U) is True
    assert [p.message for p in problems.all()] == ["b"]
    assert problems.clear(U) is False
    assert problems.clear() is True
    assert problems.all() == []
    assert problems.clear() is False


def test_empty_list_removes():
    problems = Problems()
    problems.set(U, [d(0, 0, 0, 1, 1, "a")])
    assert problems.set(U, []) is True
    assert problems.all() == [] and problems.counts(U) == (0, 0)


def test_uri_with_space_and_accent(tmp_path):
    p = tmp_path / "pasta é" / "a b.py"
    assert uri_path(p.as_uri()) == p


def test_uri_of_a_network_folder():
    path = Path("//server/share/a b.py")
    assert uri_path(path.as_uri()) == path


def test_summary():
    assert summary(2, 1) == "2 errors, 1 warning"
    assert summary(1, 0) == "1 error"
    assert summary(0, 3) == "3 warnings"
    assert summary(0, 0) == ""


def test_reveal_length():
    one_line = Problem(Path("a.py"), 2, 3, 2, 8, 1, "m")
    many_lines = Problem(Path("a.py"), 2, 3, 4, 1, 1, "m")
    empty = Problem(Path("a.py"), 2, 3, 2, 3, 1, "m")
    assert reveal_length(one_line) == 5
    assert reveal_length(many_lines) == 1
    assert reveal_length(empty) == 1
