"""Colours and kinds of the console's lines (RF-017)."""

import pytest

from pydei.studio.console_text import split_styles, stderr_kind

ESC = "\x1b"


def test_plain_line():
    assert split_styles("hello") == ("hello", [("hello", None, False)])
    assert split_styles("") == ("", [])


def test_pytest_summary():
    line = f"{ESC}[31m== {ESC}[31m{ESC}[1m1 failed{ESC}[0m, {ESC}[32m5 passed{ESC}[0m"
    assert split_styles(line) == (
        "== 1 failed, 5 passed",
        [
            ("== ", "red", False),
            ("1 failed", "red", True),
            (", ", None, False),
            ("5 passed", "green", False),
        ],
    )


def test_neighbours_of_one_style_are_one_piece():
    assert split_styles(f"{ESC}[32m.{ESC}[0m" * 3) == ("...", [("...", "green", False)])


def test_reset_bright_and_default_codes():
    line = f"{ESC}[1;91ma{ESC}[39mb{ESC}[22mc{ESC}[90md{ESC}[me"
    assert split_styles(line)[1] == [
        ("a", "red", True),
        ("b", None, True),
        ("c", None, False),
        ("d", "grey", False),
        ("e", None, False),
    ]


def test_other_codes_leave_the_text():
    # 256 colours, whose numbers aren't codes; cursor movement; a link of the terminal
    line = f"{ESC}[38;5;31ma{ESC}[48;2;1;31;32mb{ESC}[2K{ESC}]8;;http://x{ESC}\\c{ESC}]0;t\x07"
    assert split_styles(line) == ("abc", [("abc", None, False)])


@pytest.mark.parametrize(
    ("line", "kind"),
    [
        ("ValueError: INFO is missing", "err"),
        ("Traceback (most recent call last):", "err"),
        ("C:\\app\\main.py:3: DeprecationWarning: old", "warn"),
        ("WARNING:root:careful", "warn"),
        ("INFO:     Started server", "out"),
        ("[DEBUG] x", "out"),
        ("2026-12-28 10:00:00,123 - app - WARNING - low", "warn"),
        ("2026-12-28 10:00:00 INFO app: the ERROR count is 0", "out"),
        ("2026-12-28 10:00:00 ERROR app: INFO", "err"),
        ("INFORMATION", "err"),
        ("\x1b[33mWARNING\x1b[0m x", "warn"),
    ],
)
def test_stderr_kind(line, kind):
    assert stderr_kind(line, "err") == kind


def test_indented_line_follows_the_one_before():
    assert stderr_kind("  warnings.warn('old')", "warn") == "warn"
    assert stderr_kind('  File "a.py", line 3', "warn") == "err"  # a syntax error starts like this
