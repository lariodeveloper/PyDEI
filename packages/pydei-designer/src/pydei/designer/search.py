"""Search the text of every project file (spec 2026-12-13-search-replace).

Files are the ones the Explorer shows (`list_tree`), read with the editor's rules
(`read_text_file`: UTF-8 only, up to 1 MB); the others are skipped. The search is per line,
and columns are counted in UTF-16 units, as Monaco counts them.
"""

import re
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from .files import Entry, list_tree
from .textfile import TextFileError, read_text_file

MAX_RESULTS = 2000
_SNIPPET = 200  # longer lines are cut around the match


class SearchError(Exception):
    """The query can't be searched (empty, or an invalid regular expression)."""


@dataclass(frozen=True)
class Match:
    path: Path
    line: int  # 1-based
    column: int  # 1-based, UTF-16 units
    length: int  # UTF-16 units
    text: str  # the line, cut around the match when long


def compile_query(query: str, case: bool, word: bool, regex: bool) -> re.Pattern[str]:
    if not query:
        raise SearchError("Empty search")
    pattern = query if regex else re.escape(query)
    if word:
        pattern = rf"\b(?:{pattern})\b"
    flags = re.MULTILINE | (0 if case else re.IGNORECASE)
    try:
        return re.compile(pattern, flags)
    except re.error as exc:
        raise SearchError(str(exc)) from exc


def _files(entries: list[Entry]) -> Iterator[Path]:
    for entry in entries:
        if entry.is_dir:
            yield from _files(list(entry.children))
        else:
            yield entry.path


def _utf16(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _snippet(line: str, start: int) -> str:
    if len(line) <= _SNIPPET:
        return line
    begin = max(0, min(start - _SNIPPET // 4, len(line) - _SNIPPET))
    end = begin + _SNIPPET
    return ("…" if begin else "") + line[begin:end] + ("…" if end < len(line) else "")


def search_project(
    root: Path,
    pattern: re.Pattern[str],
    cancel: threading.Event | None = None,
    limit: int = MAX_RESULTS,
) -> tuple[list[Match], bool]:
    """Matches in the project's files, in Explorer order; True when cut at `limit`."""
    results: list[Match] = []
    for path in _files(list_tree(root)):
        if cancel is not None and cancel.is_set():
            break
        try:
            text = read_text_file(path).text
        except (TextFileError, OSError):
            continue
        for number, line in enumerate(text.split("\n"), 1):
            line = line.removesuffix("\r")
            for found in pattern.finditer(line):
                if len(results) == limit:
                    return results, True
                start = found.start()
                column = _utf16(line[:start]) + 1
                results.append(
                    Match(path, number, column, _utf16(found.group()), _snippet(line, start))
                )
    return results, False
