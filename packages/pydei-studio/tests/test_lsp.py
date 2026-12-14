"""Language server client (spec 2026-12-13-language-server-client)."""

from pydei.studio.lsp import apply_changes


def _r(l1, c1, l2, c2):
    return {"start": {"line": l1, "character": c1}, "end": {"line": l2, "character": c2}}


def test_apply_insert_delete_replace():
    assert apply_changes("ab\ncd\n", [{"range": _r(1, 1, 1, 1), "text": "X"}]) == "ab\ncXd\n"
    assert apply_changes("ab\ncd\n", [{"range": _r(0, 1, 1, 1), "text": ""}]) == "ad\n"
    assert apply_changes("ab\ncd", [{"range": _r(0, 0, 1, 2), "text": "z\nw"}]) == "z\nw"


def test_apply_in_order():
    changes = [{"range": _r(0, 0, 0, 0), "text": "a"}, {"range": _r(0, 1, 0, 1), "text": "b"}]
    assert apply_changes("", changes) == "ab"


def test_apply_line_endings():
    assert apply_changes("a\r\nb", [{"range": _r(1, 0, 1, 1), "text": "B"}]) == "a\r\nB"
    assert apply_changes("a\rb", [{"range": _r(1, 1, 1, 1), "text": "!"}]) == "a\rb!"


def test_apply_utf16_columns():
    # 😀 is 2 UTF-16 units: character 2 is right after it
    assert apply_changes("😀x", [{"range": _r(0, 2, 0, 3), "text": "y"}]) == "😀y"


def test_apply_full_text():
    assert apply_changes("old", [{"text": "new"}]) == "new"


def test_apply_end_of_document():
    assert apply_changes("ab", [{"range": _r(0, 2, 0, 2), "text": "\n"}]) == "ab\n"
