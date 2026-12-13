"""Insert event methods into user code, leaving every other byte unchanged (spec 6.3)."""

from dataclasses import dataclass
from pathlib import Path

import parso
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


def ensure_method(path: Path, class_name: str, method_name: str, is_async: bool) -> bool:
    """Add `def method_name(self, event)` to the class. False if the method already exists."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise CodeEditError(f"File not found: {path}") from None
    bom = _BOM if raw.startswith(_BOM) else b""
    try:
        text = raw[len(bom) :].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CodeEditError(f"{path.name} is not UTF-8: {exc}") from None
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
