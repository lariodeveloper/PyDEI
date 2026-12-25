"""The project's breakpoints (RF-018)."""

import pytest

from pydei.studio.breakpoints import Breakpoints, body_line

CODE = '''\
import x

@decorator
class Main(Base):
    """Docs."""

    def on_click(
        self,
        event,
    ):
        """More
        docs."""
        print(1)

    async def on_load(self): return 1

def documented():
    """Only docs."""

if x:
    y = 1
'''


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (1, 1),
        (3, 13),  # decorator -> class -> its first method -> that method's body
        (4, 13),
        (7, 13),
        (9, 13),
        (11, 13),  # the docstring isn't a place to stop either
        (13, 13),
        (15, 15),  # the body is on the same line
        (17, 18),
        (20, 20),
        (99, 99),
    ],
)
def test_body_line(line, expected):
    assert body_line(CODE, line) == expected


def test_body_line_with_a_syntax_error():
    assert body_line("def f(:\n    x\n", 1) == 1
    assert body_line("def f():\n    x = '\0'\n", 1) in (1, 2)


def test_lines_are_sorted_and_unique(tmp_path):
    points = Breakpoints(tmp_path)
    points.set(tmp_path / "a.py", [5, 2, 5])
    assert points.get(tmp_path / "a.py") == [2, 5]
    points.set(tmp_path / "a.py", [])
    assert points.files == {}
    assert points.get(tmp_path / "a.py") == []


def test_rename_and_remove(tmp_path):
    points = Breakpoints(tmp_path)
    points.set(tmp_path / "src" / "a.py", [1])
    points.set(tmp_path / "src2" / "b.py", [2])
    points.rename(tmp_path / "src", tmp_path / "code")
    assert points.files == {tmp_path / "code" / "a.py": [1], tmp_path / "src2" / "b.py": [2]}
    points.remove([tmp_path / "code"])
    assert points.files == {tmp_path / "src2" / "b.py": [2]}


def test_dump_and_load(tmp_path):
    points = Breakpoints(tmp_path)
    points.set(tmp_path / "src" / "olá.py", [3, 1])
    text = points.dump()
    assert str(tmp_path) not in text
    again = Breakpoints(tmp_path)
    again.load(text)
    assert again.files == points.files


@pytest.mark.parametrize("text", ["", "{", "[]", '{"a.py": 3}', '{"a.py": ["x"]}', "null"])
def test_damaged_preference_means_none(tmp_path, text):
    points = Breakpoints(tmp_path)
    points.load(text)
    assert points.files == {}
