"""Talks to pylsp for the open project (spec 2026-12-13-language-server-client). No Flet here."""

import re

_EOL = re.compile(r"\r\n|\r|\n")


def _offset(text: str, starts: list[int], position: dict) -> int:
    """The str index of an LSP position (line, UTF-16 character), clamped to its line."""
    line = position["line"]
    if line >= len(starts):
        return len(text)
    index = starts[line]
    end = starts[line + 1] if line + 1 < len(starts) else len(text)
    units = position["character"]
    while units > 0 and index < end and text[index] not in "\r\n":
        units -= 2 if ord(text[index]) > 0xFFFF else 1
        index += 1
    return index


def apply_changes(text: str, changes: list[dict]) -> str:
    """Apply LSP content changes in order; a change without `range` replaces the whole text."""
    for change in changes:
        if "range" not in change:
            text = change["text"]
            continue
        starts = [0, *(m.end() for m in _EOL.finditer(text))]
        start = _offset(text, starts, change["range"]["start"])
        end = _offset(text, starts, change["range"]["end"])
        text = text[:start] + change["text"] + text[end:]
    return text
