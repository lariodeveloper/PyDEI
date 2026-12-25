"""The breakpoints of the open project (spec 2026-12-25-breakpoints). No Flet here."""

import ast
import json
import warnings
from pathlib import Path

from .preferences import Preferences


def _is_docstring(node: ast.stmt) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def body_line(text: str, line: int) -> int:
    """Where to stop for a breakpoint asked on `line`: a `def` or `class` line runs when the
    file is imported, so it becomes the first statement of the body. Others stay."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # the user's invalid escapes are not our news
            tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return line
    for node in ast.walk(tree):  # outer blocks first
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            continue
        start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
        first = node.body[1] if len(node.body) > 1 and _is_docstring(node.body[0]) else node.body[0]
        target = min([first.lineno, *(d.lineno for d in getattr(first, "decorator_list", []))])
        if start <= line < target:
            line = target
    return line


class Breakpoints:
    """Sorted 1-based lines for each file that has any."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.files: dict[Path, list[int]] = {}
        self._stored: dict[Path, list[int]] = {}  # `files` when last saved or restored

    def get(self, path: Path) -> list[int]:
        return list(self.files.get(path, []))

    def set(self, path: Path, lines: list[int]) -> None:
        self.files.pop(path, None)
        if lines:
            self.files[path] = sorted(set(lines))

    def rename(self, old: Path, new: Path) -> None:
        """Follow a renamed file or folder."""
        self.files = {
            new / path.relative_to(old) if path.is_relative_to(old) else path: lines
            for path, lines in self.files.items()
        }

    def remove(self, paths: list[Path]) -> None:
        for path in list(self.files):
            if any(path.is_relative_to(p) for p in paths):
                del self.files[path]

    def dump(self) -> str:
        return json.dumps({p.relative_to(self.root).as_posix(): x for p, x in self.files.items()})

    def load(self, text: str) -> None:
        """Take what dump() gave; anything damaged means no breakpoints."""
        try:
            saved = {self.root / name: [int(x) for x in v] for name, v in json.loads(text).items()}
        except (ValueError, TypeError, AttributeError):
            saved = {}
        self.files = {}
        for path, lines in saved.items():
            self.set(path, lines)

    @property
    def _key(self) -> str:
        return f"breakpoints:{self.root}"

    def restore(self, prefs: Preferences) -> None:
        self.load(prefs.get(self._key) or "{}")
        self._stored = dict(self.files)

    def save(self, prefs: Preferences) -> None:
        """Save the files whose breakpoints changed here; another Studio with the same project
        open may have changed the others."""
        merged = Breakpoints(self.root)
        merged.restore(prefs)
        for path in self.files.keys() | self._stored.keys():
            if self.get(path) != self._stored.get(path, []):
                merged.set(path, self.get(path))
        prefs.set(self._key, merged.dump())
        self._stored = dict(self.files)
