"""Finds the files and lines of tracebacks in the console's text. No Flet here."""

import re
from collections.abc import Callable, Iterable
from pathlib import Path

Link = tuple[Path, int]  # a file and a line from 1

# "<string>" and the like aren't files
_LINK = re.compile(r'File "([^"<\n][^"\n]*)", line (\d+)')


def split_links(text: str) -> list[tuple[str, Link | None]]:
    """The text in pieces, each with the place it points to, if any."""
    parts: list[tuple[str, Link | None]] = []
    end = 0
    for match in _LINK.finditer(text):
        if match.start() > end:
            parts.append((text[end : match.start()], None))
        parts.append((match[0], (Path(match[1]), int(match[2]))))
        end = match.end()
    if end < len(text) or not parts:
        parts.append((text[end:], None))
    return parts


def last_link(lines: Iterable[str], wanted: Callable[[Path], bool]) -> Link | None:
    """The first link to a wanted file in `lines`, which come from the last one up."""
    for line in lines:
        for _, link in reversed(split_links(line)):
            if link is not None and wanted(link[0]):
                return link
    return None
