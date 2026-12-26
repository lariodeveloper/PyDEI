"""Insert event methods into user code and rename them, leaving every other byte unchanged
(specs 6.3 and 2026-12-26-events-sync)."""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

import parso
from parso.tree import search_ancestor
from parso.utils import split_lines

_BOM = b"\xef\xbb\xbf"


class CodeEditError(Exception):
    pass


def _is_body_comment(line: str, class_column: int) -> bool:
    stripped = line.lstrip(" \t")
    return stripped.startswith("#") and len(line) - len(stripped) > class_column


@dataclass(frozen=True)
class MethodInsert:
    """Insert `text` at the start of 1-based `line`; past the last line, at the end."""

    line: int
    text: str


@dataclass(frozen=True)
class NameEdit:
    """Replace `old` by `new` at 1-based `line` and `column` (in characters)."""

    line: int
    column: int
    old: str
    new: str


@dataclass(frozen=True)
class FormMethods:
    names: set[str]
    handlers: list[str]  # the ones an event can call, in the order of the code
    complete: bool  # False: another base class can have more


def _class(module, class_name: str):
    return next((c for c in module.iter_classdefs() if c.name.value == class_name), None)


def plan_method(
    text: str, class_name: str, method_name: str, is_async: bool
) -> MethodInsert | None:
    """Where and what to insert to add `def method_name(self, event)`; None if it exists."""
    newline = "\r\n" if "\r\n" in text else "\n"
    classdef = _class(parso.parse(text), class_name)
    if classdef is None:
        raise CodeEditError(f"Class {class_name} not found")
    if any(f.name.value == method_name for f in classdef.iter_funcdefs()):
        return None
    suite = classdef.children[-1]
    if suite.type != "suite":
        raise CodeEditError(f"Class {class_name} has its body on one line")

    lines = split_lines(text, keepends=True)
    first = next(c for c in suite.children if c.type != "newline")
    row, column = first.start_pos
    indent = lines[row - 1][:column]

    # Last line of the class: its last code line, plus indented comments that follow it.
    end_row, end_col = classdef.end_pos
    last = end_row if end_col else end_row - 1
    scan = last
    while scan < len(lines) and (
        not lines[scan].strip() or _is_body_comment(lines[scan], classdef.start_pos[1])
    ):
        scan += 1
        if lines[scan - 1].strip():
            last = scan

    lead = "" if lines[last - 1].endswith(("\n", "\r")) else newline
    method = (
        f"{lead}{newline}{indent}{'async ' if is_async else ''}def {method_name}(self, event):"
        f"{newline}{indent}{indent}pass{newline}"
    )
    return MethodInsert(last + 1, method)


def find_method(text: str, class_name: str, method_name: str) -> tuple[int, int] | None:
    """1-based line and column of the method's name in the class; None if missing."""
    classdef = _class(parso.parse(text), class_name)
    if classdef is None:
        return None
    for funcdef in classdef.iter_funcdefs():
        if funcdef.name.value == method_name:
            row, column = funcdef.name.start_pos
            return row, column + 1
    return None


def _own_names(node) -> Iterator:
    """The names in a class, without the ones of the classes inside it."""
    for child in getattr(node, "children", ()):
        if child.type == "name":
            yield child
        elif child.type != "classdef":
            yield from _own_names(child)


def _on_self(name) -> bool:
    dot = name.get_previous_leaf()
    if dot != ".":
        return False
    owner = dot.get_previous_leaf()
    return owner.value == "self" and owner.get_previous_leaf() != "."


def plan_rename(text: str, class_name: str, names: Mapping[str, str]) -> list[NameEdit]:
    """The edits that rename methods and `self.<name>` in the class. CodeEditError if the class
    already uses a new name for something else."""
    classdef = _class(parso.parse(text), class_name)
    if classdef is None:
        return []
    methods = [f.name for f in classdef.iter_funcdefs()]
    own = list(_own_names(classdef.children[-1]))
    uses = [n for n in own if n in methods or _on_self(n)]
    fields = [n for n in own if n.is_definition() and not search_ancestor(n, "funcdef")]
    taken = {n.value for n in (*uses, *fields)}
    edits = [
        NameEdit(n.start_pos[0], n.start_pos[1] + 1, n.value, names[n.value])
        for n in uses
        if n.value in names
    ]
    for new in dict.fromkeys(e.new for e in edits):
        if new in taken:
            raise CodeEditError(f"{class_name} already uses the name {new}")
    return edits


def apply_edits(text: str, edits: list[NameEdit]) -> str:
    lines = split_lines(text, keepends=True)
    for e in reversed(edits):
        line, start = lines[e.line - 1], e.column - 1
        lines[e.line - 1] = line[:start] + e.new + line[start + len(e.old) :]
    return "".join(lines)


def _takes_event(funcdef) -> bool:
    """Whether `self.method(event)` is a valid call."""
    required = most = 0
    after_star = False
    for p in funcdef.children[2].children[1:-1]:
        if p.type != "param":
            after_star = after_star or p == "*"
        elif p.star_count == 1:
            most, after_star = float("inf"), True
        elif p.star_count == 0 and after_star:
            if p.default is None:
                return False
        elif p.star_count == 0:
            most += 1
            required += p.default is None
    return required <= 2 <= most


def form_methods(text: str, class_name: str) -> FormMethods | None:
    """The methods written in the form's class; None if there is no such class."""
    classdef = _class(parso.parse(text), class_name)
    if classdef is None:
        return None
    methods = list(classdef.iter_funcdefs())
    bases = classdef.get_super_arglist()
    return FormMethods(
        {f.name.value for f in methods},
        list(dict.fromkeys(f.name.value for f in methods if _takes_event(f))),
        bases is None or bases.type != "arglist",
    )


def read_code(path: Path) -> str:
    """The text of a code file, without its BOM."""
    return _read(path)[1]


def _read(path: Path) -> tuple[bytes, str]:
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise CodeEditError(f"File not found: {path}") from None
    bom = _BOM if raw.startswith(_BOM) else b""
    try:
        return bom, raw[len(bom) :].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CodeEditError(f"{path.name} is not UTF-8: {exc}") from None


def rename_in_file(path: Path, edits: list[NameEdit]) -> None:
    bom, text = _read(path)
    path.write_bytes(bom + apply_edits(text, edits).encode("utf-8"))


def ensure_method(path: Path, class_name: str, method_name: str, is_async: bool) -> bool:
    """Add `def method_name(self, event)` to the class. False if the method already exists."""
    bom, text = _read(path)
    try:
        insert = plan_method(text, class_name, method_name, is_async)
    except CodeEditError as exc:
        raise CodeEditError(f"{exc} in {path.name}") from None
    if insert is None:
        return False
    lines = split_lines(text, keepends=True)
    head = "".join(lines[: insert.line - 1])
    result = head + insert.text + "".join(lines[insert.line - 1 :])
    path.write_bytes(bom + result.encode("utf-8"))
    return True
