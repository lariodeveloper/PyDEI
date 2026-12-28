"""Finds the files and lines of tracebacks in the console's text. No Flet here."""

import re
from collections.abc import Callable, Iterable
from pathlib import Path

from .console_text import WARNING

Link = tuple[Path, int]  # a file and a line from 1

_LINK = re.compile(
    r'File "([^"<\n][^"\n]*)", line (\d+)'  # "<string>" and the like aren't files
    # pytest and warnings: "file.py:3: "
    r'|^(?P<indent>[ \t]*)((?:[A-Za-z]:)?[^\s:"<>][^:"<>\n]*\.pyw?):(\d+)(?=: )',
    re.MULTILINE,
)


def split_links(text: str) -> list[tuple[str, Link | None]]:
    """The text in pieces, each with the place it points to, if any."""
    parts: list[tuple[str, Link | None]] = []
    end = 0
    for match in _LINK.finditer(text):
        start = match.start() + len(match["indent"] or "")
        if start > end:
            parts.append((text[end:start], None))
        path, line = match[1] or match[4], match[2] or match[5]
        parts.append((text[start : match.end()], (Path(path), int(line))))
        end = match.end()
    if end < len(text) or not parts:
        parts.append((text[end:], None))
    return parts


def last_link(lines: Iterable[str], wanted: Callable[[Path], bool]) -> Link | None:
    """The first link to a wanted file in `lines`, which come from the last one up."""
    for line in lines:
        if WARNING.match(line):
            continue
        for _, link in reversed(split_links(line)):
            if link is not None and wanted(link[0]):
                return link
    return None
