"""Search the text of every project file (spec 2026-12-13-search-replace).

Files are the ones the Explorer shows (`list_tree`), read with the editor's rules
(`read_text_file`: UTF-8 only, up to 1 MB); the others are skipped. The search is per line,
and columns are counted in UTF-16 units, as Monaco counts them. Replacing works on the lines
the search read, so a file changed since then is left alone (spec 2026-12-26-find-replace).
"""

import re
import threading
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from .files import Entry, IgnoreRules, _is_generated, list_tree
from .textfile import TextFileError, read_text_file

MAX_RESULTS = 500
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
    start: int = field(default=0, compare=False)  # of the match, in `text`
    found: re.Match[str] | None = field(default=None, compare=False)  # in the whole line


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


def _snippet(line: str, start: int) -> tuple[str, int]:
    """The line cut around the match, and where the match starts in it."""
    if len(line) <= _SNIPPET:
        return line, start
    begin = max(0, min(start - _SNIPPET // 4, len(line) - _SNIPPET))
    end = begin + _SNIPPET
    text = ("…" if begin else "") + line[begin:end] + ("…" if end < len(line) else "")
    return text, start - begin + bool(begin)


def _rules(patterns: str) -> IgnoreRules | None:
    """Patterns separated by commas, as in .gitignore; None when there are none."""
    lines = [p.strip().replace("\\", "/") for p in patterns.split(",")]
    return IgnoreRules(lines) if any(lines) else None


def _covers(rules: IgnoreRules, path: Path, root: Path) -> bool:
    """Whether a pattern names the file or a folder it is in."""
    rel = path.relative_to(root)
    folders = [p.as_posix() for p in rel.parents][:-1]  # without "."
    return rules.ignored(rel.as_posix(), False) or any(rules.ignored(p, True) for p in folders)


def search_project(
    root: Path,
    pattern: re.Pattern[str],
    cancel: threading.Event | None = None,
    limit: int = MAX_RESULTS,
    include: str = "",
    exclude: str = "",
    texts: Mapping[Path, str] | None = None,
) -> tuple[list[Match], bool]:
    """Matches in the project's files, in Explorer order; True when cut at `limit`. `texts` has
    the files whose text is not the one on disk."""
    results: list[Match] = []
    texts = texts or {}
    only, without = _rules(include), _rules(exclude)
    for path in _files(list_tree(root)):
        if cancel is not None and cancel.is_set():
            break
        if only is not None and not _covers(only, path, root):
            continue
        if without is not None and _covers(without, path, root):
            continue
        try:
            text = texts[path] if path in texts else read_text_file(path).text
        except (TextFileError, OSError):
            continue
        for number, line in enumerate(text.split("\n"), 1):
            line = line.removesuffix("\r")
            for found in pattern.finditer(line):
                if len(results) == limit:
                    return results, True
                start = found.start()
                column = _utf16(line[:start]) + 1
                length = _utf16(found.group())
                results.append(Match(path, number, column, length, *_snippet(line, start), found))
    return results, False


_CODE = re.compile(r"\$(?:(\$)|(&)|(\d{1,2}))|\\([nt\\])")


def replacement(found: re.Match[str], template: str, regex: bool) -> str:
    """The text that takes the match's place; with `regex`, `$1` and the like as in Monaco."""
    if not regex:
        return template

    def expand(code: re.Match[str]) -> str:
        dollar, whole, digits, escape = code.groups()
        if dollar:
            return "$"
        if whole:
            return found.group()
        if escape:
            return {"n": "\n", "t": "\t"}.get(escape, escape)
        for size in range(len(digits), 0, -1):  # $12 is $1 and a 2 when there is no group 12
            if int(digits[:size]) <= found.re.groups:
                return (found.group(int(digits[:size])) or "") + digits[size:]
        return code.group()

    return _CODE.sub(expand, template)


def replace_matches(text: str, matches: list[Match], template: str, regex: bool) -> str | None:
    """`text` with the matches of its file replaced; None if one of their lines has changed."""
    lines = text.split("\n")
    if any(m.line > len(lines) or lines[m.line - 1] != m.found.string for m in matches):
        return None
    for m in reversed(matches):
        line = lines[m.line - 1]
        new = replacement(m.found, template, regex)
        lines[m.line - 1] = line[: m.found.start()] + new + line[m.found.end() :]
    return "\n".join(lines)


def replaceable(path: Path) -> bool:
    """The designer writes a form's .pydeiform and its generated class: only it changes them."""
    return path.suffix != ".pydeiform" and not _is_generated(path)
