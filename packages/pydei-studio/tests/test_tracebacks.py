"""Files and lines in the console's text (RF-017)."""

from pathlib import Path

from pydei.studio.tracebacks import last_link, split_links

TRACE = """\
Traceback (most recent call last):
  File "C:\\Café App\\src\\main.py", line 6, in <module>
    run()
  File "<string>", line 1, in <module>
  File "C:\\lib\\json.py", line 40, in loads
ValueError: x"""


def test_split_links():
    parts = split_links(TRACE)
    assert "".join(text for text, _ in parts) == TRACE  # selecting copies the same text
    assert [(text, link) for text, link in parts if link] == [
        ('File "C:\\Café App\\src\\main.py", line 6', (Path("C:\\Café App\\src\\main.py"), 6)),
        ('File "C:\\lib\\json.py", line 40', (Path("C:\\lib\\json.py"), 40)),
    ]


def test_text_without_links():
    assert split_links("hello") == [("hello", None)]
    assert split_links('File "a.py" has 3 lines') == [('File "a.py" has 3 lines', None)]


def test_syntax_error_and_exception_group():
    text = '  File "src/a.py", line 3\n  |   File "b.py", line 4, in f'
    assert [link for _, link in split_links(text) if link] == [
        (Path("src/a.py"), 3),
        (Path("b.py"), 4),
    ]


def test_last_link_wanted():
    lines = TRACE.split("\n")[::-1]
    assert last_link(lines, lambda path: "lib" not in path.parts) == (
        Path("C:\\Café App\\src\\main.py"),
        6,
    )
    assert last_link(lines, lambda path: False) is None
    assert last_link(["hello"], lambda path: True) is None
    two = ['File "a.py", line 1 File "b.py", line 2']
    assert last_link(two, lambda path: True) == (Path("b.py"), 2)


def test_short_places_are_links():
    text = (
        "tests\\test_a.py:8: in test_total\n"
        "  C:\\Café App\\src\\main.py:3: UserWarning: old\n"
        "see a.py:4 or http://x.py:80: no\n"
        "tests/test_a.py::test_total"
    )
    parts = split_links(text)
    assert "".join(piece for piece, _ in parts) == text
    assert [part for part in parts if part[1]] == [
        ("tests\\test_a.py:8", (Path("tests\\test_a.py"), 8)),
        ("C:\\Café App\\src\\main.py:3", (Path("C:\\Café App\\src\\main.py"), 3)),
    ]


def test_a_warning_is_not_the_last_error():
    lines = ["  src/a.py:3: UserWarning: old", "tests/test_a.py:8: in test_total"]
    assert last_link(lines, lambda path: True) == (Path("tests/test_a.py"), 8)
