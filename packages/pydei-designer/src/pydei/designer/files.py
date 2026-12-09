"""Project files for the Studio explorer: listing, hiding, creating, renaming, deleting."""

import re
from pathlib import Path

ALWAYS_HIDDEN = frozenset({".venv", "__pycache__", ".git"})


def _translate(pattern: str) -> str:
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return "".join(out)


class IgnoreRules:
    """The subset of the .gitignore format described in the task 5 spec."""

    def __init__(self, lines: list[str]) -> None:
        self._rules: list[tuple[re.Pattern[str], bool, bool]] = []
        for raw in lines:
            pattern = raw.strip()
            if not pattern or pattern.startswith("#"):
                continue
            negate = pattern.startswith("!")
            pattern = pattern.removeprefix("!")
            dir_only = pattern.endswith("/")
            pattern = pattern.rstrip("/")
            anchored = "/" in pattern
            regex = _translate(pattern.lstrip("/"))
            if not anchored:
                regex = "(?:.*/)?" + regex
            self._rules.append((re.compile(regex), negate, dir_only))

    def ignored(self, rel: str, is_dir: bool) -> bool:
        result = False
        for regex, negate, dir_only in self._rules:
            if dir_only and not is_dir:
                continue
            if regex.fullmatch(rel):
                result = not negate
        return result


def load_ignore(root: Path) -> IgnoreRules:
    path = root / ".gitignore"
    if not path.is_file():
        return IgnoreRules([])
    return IgnoreRules(path.read_text(encoding="utf-8-sig", errors="replace").splitlines())
