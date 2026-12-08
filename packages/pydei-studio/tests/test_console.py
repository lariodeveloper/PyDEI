from pydei.studio.console import ConsoleBuffer


def test_keeps_last_lines():
    buf = ConsoleBuffer(max_lines=3)
    for i in range(5):
        buf.append("out", str(i))
    assert buf.lines == [("out", "2"), ("out", "3"), ("out", "4")]


def test_default_limit_is_5000():
    buf = ConsoleBuffer()
    for i in range(5001):
        buf.append("out", str(i))
    assert len(buf.lines) == 5000
    assert buf.lines[0] == ("out", "1")


def test_clear_and_kinds():
    buf = ConsoleBuffer()
    buf.append("err", "boom")
    buf.append("info", "x")
    assert buf.lines == [("err", "boom"), ("info", "x")]
    buf.clear()
    assert buf.lines == []
