"""Project-wide text search (spec 2026-12-13-search-replace)."""

import threading

import pytest

from pydei.designer import search
from pydei.designer.search import (
    MAX_RESULTS,
    Match,
    SearchError,
    compile_query,
    search_project,
)


def _write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def test_literal_escapes_metacharacters():
    pattern = compile_query("a.b(", False, False, False)
    assert pattern.search("x a.b( y")
    assert not pattern.search("axb(")


def test_word_and_case():
    assert not compile_query("on", False, True, False).search("done")
    assert compile_query("on", False, True, False).search("turn on now")
    assert not compile_query("On", True, False, False).search("on")
    assert compile_query("On", False, False, False).search("on")


def test_regex_is_used_as_given():
    assert compile_query(r"fo+\b", True, False, True).search("a fooo")


@pytest.mark.parametrize(("query", "regex"), [("(", True), ("", False)])
def test_invalid_regex_and_empty_query_raise(query, regex):
    with pytest.raises(SearchError):
        compile_query(query, False, False, regex)


def test_results_in_tree_order_with_positions(tmp_path):
    _write(tmp_path / "b" / "x.py", "a\nfoo bar foo\n")
    _write(tmp_path / "a.py", "foo")
    matches, truncated = search_project(tmp_path, compile_query("foo", True, False, False))
    assert not truncated
    # folders first, as in the Explorer
    assert matches == [
        Match(tmp_path / "b" / "x.py", 2, 1, 3, "foo bar foo"),
        Match(tmp_path / "b" / "x.py", 2, 9, 3, "foo bar foo"),
        Match(tmp_path / "a.py", 1, 1, 3, "foo"),
    ]


def test_skips_hidden_large_and_non_utf8(tmp_path):
    _write(tmp_path / ".venv" / "lib.py", "foo")
    _write(tmp_path / ".gitignore", "build/\n")
    _write(tmp_path / "build" / "out.py", "foo")
    (tmp_path / "big.txt").write_bytes(b"foo" + b"x" * 1_048_574)
    (tmp_path / "latin.txt").write_bytes(b"foo \xff")
    _write(tmp_path / "ok.py", "foo")
    matches, _ = search_project(tmp_path, compile_query("foo", True, False, False))
    assert [m.path.name for m in matches] == ["ok.py"]


def test_crlf_and_emoji_columns(tmp_path):
    _write(tmp_path / "a.py", "x\r\n😀 foo\r\n")
    matches, _ = search_project(tmp_path, compile_query("foo", True, False, False))
    assert [(m.line, m.column, m.length, m.text) for m in matches] == [(2, 4, 3, "😀 foo")]


def test_length_counts_utf16_units(tmp_path):
    _write(tmp_path / "a.py", "a😀b")
    matches, _ = search_project(tmp_path, compile_query("😀b", True, False, False))
    assert (matches[0].column, matches[0].length) == (2, 3)


def test_limit_truncates(tmp_path):
    _write(tmp_path / "a.py", "foo foo foo")
    matches, truncated = search_project(tmp_path, compile_query("foo", True, False, False), limit=2)
    assert len(matches) == 2 and truncated


def test_limit_reached_exactly_is_not_truncated(tmp_path):
    _write(tmp_path / "a.py", "foo foo")
    _, truncated = search_project(tmp_path, compile_query("foo", True, False, False), limit=2)
    assert not truncated


def test_empty_matches_respect_limit(tmp_path):
    _write(tmp_path / "a.py", "abc\n" * 100)
    matches, truncated = search_project(tmp_path, compile_query("x*", True, False, True), limit=5)
    assert len(matches) == 5 and truncated
    assert matches[0].length == 0


def test_default_limit_is_max_results(tmp_path):
    _write(tmp_path / "a.py", "a\n" * (MAX_RESULTS + 1))
    matches, truncated = search_project(tmp_path, compile_query("a", True, False, False))
    assert len(matches) == MAX_RESULTS and truncated


def test_cancel_stops_between_files(tmp_path):
    _write(tmp_path / "a.py", "foo")
    cancel = threading.Event()
    cancel.set()
    assert search_project(tmp_path, compile_query("foo", True, False, False), cancel) == ([], False)


def test_vanished_file_is_skipped(tmp_path, monkeypatch):
    _write(tmp_path / "a.py", "foo")
    _write(tmp_path / "b.py", "foo")
    real = search.read_text_file

    def read(path):
        if path.name == "a.py":
            raise FileNotFoundError(path)
        return real(path)

    monkeypatch.setattr(search, "read_text_file", read)
    matches, _ = search_project(tmp_path, compile_query("foo", True, False, False))
    assert [m.path.name for m in matches] == ["b.py"]


def test_long_line_is_cut_around_match(tmp_path):
    _write(tmp_path / "a.py", "x" * 300 + "NEEDLE" + "y" * 300)
    (match,), _ = search_project(tmp_path, compile_query("NEEDLE", True, False, False))
    assert "NEEDLE" in match.text
    assert len(match.text) <= 202
    assert match.text.startswith("…") and match.text.endswith("…")
    assert match.column == 301


def test_long_line_match_near_start_keeps_start(tmp_path):
    _write(tmp_path / "a.py", "NEEDLE" + "y" * 300)
    (match,), _ = search_project(tmp_path, compile_query("NEEDLE", True, False, False))
    assert match.text.startswith("NEEDLE") and match.text.endswith("…")
