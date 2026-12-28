"""Reads the colours and the kind of a line of the console. No Flet here."""

import re

Piece = tuple[str, str | None, bool]  # text, colour name and bold

# A colour code; any other code of a terminal: a command, or a title or link with its text
_CODES = re.compile(r"\x1b\[([\d;]*)m|\x1b\[[0-?]*[ -/]*[@-~]|\x1b\].*?(?:\x07|\x1b\\)")
_COLOURS = (None, "red", "green", "yellow", "blue", "purple", "cyan", None)

# "file.py:3: UserWarning: text", as Python and pytest show a warning
WARNING = re.compile(r"\s*\S.*?:\d+: \w*Warning: ")
# The level at the start of a line of a log, or after its date
_LEVEL = re.compile(r"(?:[^A-Za-z]*|\W*\d.*?\W)(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL)\b")
_LEVEL_KINDS = {"DEBUG": "out", "INFO": "out", "WARN": "warn", "WARNING": "warn"}


def _apply(codes: str, colour: str | None, bold: bool) -> tuple[str | None, bool]:
    numbers = [int(n or 0) for n in codes.split(";")]
    while numbers:
        n = numbers.pop(0)
        if n == 0:
            colour, bold = None, False
        elif n in (1, 22):
            bold = n == 1
        elif n in (38, 48):  # one of 256 colours, or red, green and blue: not drawn
            del numbers[: 2 if numbers[:1] == [5] else 4]
        elif n == 39:
            colour = None
        elif 30 <= n <= 37 or 90 <= n <= 97:
            colour = "grey" if n == 90 else _COLOURS[n % 10]
    return colour, bold


def split_styles(line: str) -> tuple[str, list[Piece]]:
    """The line without its codes, and its pieces with their colours.

    ponytail: each line starts plain; a colour left open for the next lines needs state per stream.
    """
    if "\x1b" not in line:
        return line, [(line, None, False)] if line else []
    pieces: list[Piece] = []
    colour, bold, end = None, False, 0

    def add(text: str) -> None:
        if pieces and pieces[-1][1:] == (colour, bold):
            text = pieces.pop()[0] + text
        if text:
            pieces.append((text, colour, bold))

    for match in _CODES.finditer(line):
        add(line[end : match.start()])
        if match[1] is not None:
            colour, bold = _apply(match[1], colour, bold)
        end = match.end()
    add(line[end:])
    return "".join(piece[0] for piece in pieces), pieces


def stderr_kind(line: str, before: str) -> str:
    """The kind of a line of stderr, where warnings and logs go too; `before` is the last one's."""
    line = split_styles(line)[0]
    if WARNING.match(line):
        return "warn"
    if line[:1].isspace():  # more of the line before, but for where a syntax error is
        return "err" if line.lstrip().startswith('File "') else before
    level = _LEVEL.match(line)
    return _LEVEL_KINDS.get(level[1], "err") if level else "err"
